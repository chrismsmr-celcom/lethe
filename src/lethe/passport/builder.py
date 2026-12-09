"""Build signed Dataset Passports from an inspected dataset."""

import hashlib
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from lethe import __version__
from lethe.core.errors import PassportError
from lethe.crypto.signing import load_private_key, public_key_id, sign_payload
from lethe.dataset import detect_dataset
from lethe.inventory import build_inventory
from lethe.passport.models import (
    ConsentDeclarations,
    DatasetPassport,
    DatasetRecord,
    FileRecord,
    InspectionReference,
    PassportPayload,
    PassportSignature,
    ProvenanceDeclarations,
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_passport(
    dataset_root: Path,
    private_key_path: Path,
    *,
    report_path: Path | None = None,
    claims_path: Path | None = None,
) -> DatasetPassport:
    descriptor = detect_dataset(dataset_root)
    root = descriptor.root
    for output in (report_path, claims_path):
        if output is not None:
            resolved = output.expanduser().resolve()
            if resolved == root or root in resolved.parents:
                raise PassportError("Passport inputs/outputs must be outside the dataset directory")

    inventory = build_inventory(root, hash_files=True)
    files = tuple(
        FileRecord(path=item.path, size_bytes=item.size_bytes, sha256=item.sha256 or "")
        for item in inventory
    )
    inspection = InspectionReference()
    if report_path is not None:
        if not report_path.is_file():
            raise PassportError(f"Inspection report does not exist: {report_path}")
        inspection = InspectionReference(
            status="complete",
            report_path=report_path.name,
            report_sha256=_sha256_file(report_path),
        )

    provenance = ProvenanceDeclarations()
    consent = ConsentDeclarations()
    if claims_path is not None:
        try:
            claims = json.loads(claims_path.read_text(encoding="utf-8"))
            provenance = ProvenanceDeclarations.model_validate(claims.get("provenance", {}))
            consent = ConsentDeclarations.model_validate(claims.get("consent", {}))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError, ValueError) as exc:
            raise PassportError(f"Invalid claims file: {claims_path}") from exc

    payload = PassportPayload(
        passport_id=str(uuid.uuid4()),
        created_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        lethe_version=__version__,
        dataset=DatasetRecord(
            format=descriptor.format,
            format_version=descriptor.format_version,
            robot_type=descriptor.robot_type,
            fps=descriptor.fps,
            features=descriptor.features,
        ),
        files=files,
        inspection=inspection,
        provenance=provenance,
        consent=consent,
    )
    private_key = load_private_key(private_key_path)
    public_key = private_key.public_key()
    signature = sign_payload(payload.model_dump(mode="json"), private_key)
    return DatasetPassport(
        payload=payload,
        signature=PassportSignature(
            key_id=public_key_id(public_key),
            value=signature,
        ),
    )
