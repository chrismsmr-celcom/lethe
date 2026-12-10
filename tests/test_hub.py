import hashlib
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from lethe.core.errors import LetheError
from lethe.hub import download_hub_dataset, verify_hub_dataset


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\\0".encode() + data).hexdigest()


def install_fake_hub(monkeypatch, files: dict[str, bytes], commit: str = "a" * 40):
    siblings = []
    for name, data in files.items():
        siblings.append(SimpleNamespace(
            rfilename=name,
            size=len(data),
            blob_id=git_blob_sha1(data),
            lfs={"sha256": hashlib.sha256(data).hexdigest()},
        ))

    class FakeApi:
        def __init__(self, token=None):
            self.token = token

        def dataset_info(self, repo_id, revision, files_metadata):
            assert repo_id == "org/robot-data"
            assert files_metadata is True
            return SimpleNamespace(sha=commit, siblings=siblings)

    def fake_snapshot_download(repo_id, repo_type, revision, local_dir, token):
        assert repo_id == "org/robot-data"
        assert repo_type == "dataset"
        assert revision == commit
        root = Path(local_dir)
        for name, data in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return str(root)

    fake_module = ModuleType("huggingface_hub")
    fake_module.HfApi = FakeApi
    fake_module.snapshot_download = fake_snapshot_download
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake_module)
    return commit


def test_download_resolves_revision_and_verifies_files(tmp_path, monkeypatch):
    files = {"meta/info.json": b'{"codebase_version":"v3.0"}', "data/chunk.parquet": b"parquet"}
    commit = install_fake_hub(monkeypatch, files)
    destination = tmp_path / "dataset"

    result = download_hub_dataset("org/robot-data", destination, revision="main")

    assert result["status"] == "DOWNLOADED_AND_VERIFIED"
    assert result["resolved_commit"] == commit
    assert result["file_count"] == 2
    manifest = json.loads(Path(result["manifest"]).read_text(encoding="utf-8"))
    assert manifest["resolved_commit"] == commit
    assert manifest["integrity"] == "verified"
    assert len(manifest["files"]) == 2
    assert manifest["files"][0]["sha256"]


def test_verify_requires_exact_commit_sha(tmp_path, monkeypatch):
    files = {"meta/info.json": b"metadata"}
    install_fake_hub(monkeypatch, files)
    destination = tmp_path / "dataset"
    destination.mkdir()
    (destination / "meta").mkdir()
    (destination / "meta" / "info.json").write_bytes(b"metadata")

    with pytest.raises(LetheError, match="immutable commit SHA"):
        verify_hub_dataset("org/robot-data", destination, revision="main")


def test_verify_detects_modified_download(tmp_path, monkeypatch):
    files = {"meta/info.json": b"metadata"}
    commit = install_fake_hub(monkeypatch, files)
    destination = tmp_path / "dataset"
    destination.mkdir()
    (destination / "meta").mkdir()
    (destination / "meta" / "info.json").write_bytes(b"tampered")

    with pytest.raises(LetheError, match="Git blob hash mismatch"):
        verify_hub_dataset("org/robot-data", destination, revision=commit)


def test_download_rejects_non_empty_destination(tmp_path, monkeypatch):
    install_fake_hub(monkeypatch, {"meta/info.json": b"metadata"})
    destination = tmp_path / "dataset"
    destination.mkdir()
    (destination / "existing.txt").write_text("keep", encoding="utf-8")

    with pytest.raises(LetheError, match="empty directory"):
        download_hub_dataset("org/robot-data", destination)


def test_hub_metadata_path_traversal_is_rejected(tmp_path, monkeypatch):
    install_fake_hub(monkeypatch, {"../escape.txt": b"unsafe"})

    with pytest.raises(LetheError, match="Unsafe path"):
        download_hub_dataset("org/robot-data", tmp_path / "dataset")
