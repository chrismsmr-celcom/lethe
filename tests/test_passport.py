import json
from pathlib import Path

import pytest

from typer.testing import CliRunner

from lethe.cli import app
from lethe.core.errors import PassportError
from lethe.crypto.signing import generate_keypair, load_private_key
from lethe.passport import create_passport, verify_passport


def make_dataset(root: Path) -> Path:
    (root / "meta" / "episodes" / "chunk-000").mkdir(parents=True)
    (root / "data" / "chunk-000").mkdir(parents=True)
    (root / "meta" / "info.json").write_text(json.dumps({
        "codebase_version": "v3.0", "fps": 30,
        "features": {"observation.state": {"dtype": "float32", "shape": [6]}},
    }), encoding="utf-8")
    (root / "meta" / "episodes" / "chunk-000" / "file-000.parquet").write_bytes(b"episodes")
    (root / "data" / "chunk-000" / "file-000.parquet").write_bytes(b"frames")
    return root


def test_passport_round_trip_and_tamper_detection(tmp_path: Path) -> None:
    dataset = make_dataset(tmp_path / "dataset")
    private_key = tmp_path / "private.pem"
    public_key = tmp_path / "public.pem"
    generate_keypair(private_key, public_key, b'test-passphrase-123')
    passport = create_passport(dataset, private_key, private_key_password=b'test-passphrase-123')
    serialized = passport.model_dump_json()
    assert "file-000.parquet" not in serialized
    assert '"path_id"' in serialized
    passport_path = tmp_path / "passport.json"
    passport_path.write_text(passport.model_dump_json(indent=2), encoding="utf-8")

    result = verify_passport(passport_path, dataset, public_key)
    assert result["status"] == "INTACT"
    assert result["files_verified"] == 3

    (dataset / "data" / "chunk-000" / "file-000.parquet").write_bytes(b"tampered")
    result = verify_passport(passport_path, dataset, public_key)
    assert result["status"] == "MODIFIED"
    assert len(result["changed_file_ids"]) == 1


def test_wrong_trusted_key_is_rejected(tmp_path: Path) -> None:
    dataset = make_dataset(tmp_path / "dataset")
    private_key = tmp_path / "private.pem"
    public_key = tmp_path / "public.pem"
    wrong_private = tmp_path / "wrong-private.pem"
    wrong_public = tmp_path / "wrong-public.pem"
    generate_keypair(private_key, public_key, b'test-passphrase-123')
    generate_keypair(wrong_private, wrong_public, b'test-passphrase-123')
    passport = create_passport(dataset, private_key, private_key_password=b'test-passphrase-123')
    passport_path = tmp_path / "passport.json"
    passport_path.write_text(passport.model_dump_json(), encoding="utf-8")

    assert verify_passport(passport_path, dataset, wrong_public)["status"] == "KEY_NOT_TRUSTED"


def test_signature_tampering_is_rejected(tmp_path: Path) -> None:
    dataset = make_dataset(tmp_path / "dataset")
    private_key = tmp_path / "private.pem"
    public_key = tmp_path / "public.pem"
    generate_keypair(private_key, public_key, b'test-passphrase-123')
    passport = create_passport(dataset, private_key, private_key_password=b'test-passphrase-123').model_dump(mode="json")
    passport["payload"]["dataset"]["robot_type"] = "forged"
    passport_path = tmp_path / "passport.json"
    passport_path.write_text(json.dumps(passport), encoding="utf-8")

    assert verify_passport(passport_path, dataset, public_key)["status"] == "SIGNATURE_INVALID"



def test_private_key_is_encrypted_and_rejects_wrong_password(tmp_path: Path) -> None:
    private_key = tmp_path / "private.pem"
    public_key = tmp_path / "public.pem"
    generate_keypair(private_key, public_key, b"test-passphrase-123")
    assert b"ENCRYPTED" in private_key.read_bytes()
    with pytest.raises(PassportError):
        load_private_key(private_key, password=b"incorrect-password")
    assert load_private_key(private_key, password=b"test-passphrase-123") is not None


def test_keygen_cli_refuses_overwrite(tmp_path: Path) -> None:
    runner = CliRunner()
    output = tmp_path / "keys"
    first = runner.invoke(app, ["keygen", "--output-dir", str(output)], input="test-passphrase-123\ntest-passphrase-123\n")
    second = runner.invoke(app, ["keygen", "--output-dir", str(output)], input="test-passphrase-123\ntest-passphrase-123\n")
    assert first.exit_code == 0
    assert second.exit_code == 2


def test_verify_cli_returns_nonzero_for_tampering(tmp_path: Path) -> None:
    dataset = make_dataset(tmp_path / "dataset")
    private_key = tmp_path / "private.pem"
    public_key = tmp_path / "public.pem"
    generate_keypair(private_key, public_key, b'test-passphrase-123')
    passport = create_passport(dataset, private_key, private_key_password=b'test-passphrase-123')
    passport_path = tmp_path / "passport.json"
    passport_path.write_text(passport.model_dump_json(), encoding="utf-8")
    (dataset / "extra.txt").write_text("new file")

    result = CliRunner().invoke(app, ["verify", str(passport_path), str(dataset), "--pubkey", str(public_key)])
    assert result.exit_code == 1
    assert json.loads(result.output)["status"] == "MODIFIED"


def test_missing_file_is_reported_without_disclosing_path(tmp_path: Path) -> None:
    dataset = make_dataset(tmp_path / "dataset")
    private_key = tmp_path / "private.pem"
    public_key = tmp_path / "public.pem"
    generate_keypair(private_key, public_key, b'test-passphrase-123')
    passport = create_passport(dataset, private_key, private_key_password=b'test-passphrase-123')
    passport_path = tmp_path / "passport.json"
    passport_path.write_text(passport.model_dump_json(), encoding="utf-8")
    (dataset / "data" / "chunk-000" / "file-000.parquet").unlink()

    result = verify_passport(passport_path, dataset, public_key)
    assert result["status"] == "MODIFIED"
    assert len(result["missing_file_ids"]) == 1
    assert "file-000.parquet" not in json.dumps(result)
