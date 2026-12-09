"""Verify Dataset Passport signatures and dataset file integrity."""

import json
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from lethe.core.errors import LetheError, PassportError
from lethe.crypto.signing import load_public_key, public_key_id, verify_payload
from lethe.dataset import detect_dataset
from lethe.inventory import build_inventory, hash_file
from lethe.passport.models import DatasetPassport

VerificationStatus = Literal[
    "INTACT",
    "MODIFIED",
    "REPORT_MISMATCH",
    "SIGNATURE_INVALID",
    "KEY_NOT_TRUSTED",
    "INVALID_PASSPORT",
]


def verify_passport(
    passport_path: Path,
    dataset_root: Path,
    trusted_public_key_path: Path,
    report_path: Path | None = None,
) -> dict:
    try:
        raw = json.loads(passport_path.read_text(encoding="utf-8"))
        passport = DatasetPassport.model_validate(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
        return {"status": "INVALID_PASSPORT", "message": str(exc)}

    try:
        trusted_key = load_public_key(trusted_public_key_path)
        actual_key_id = public_key_id(trusted_key)
    except PassportError as exc:
        return {"status": "KEY_NOT_TRUSTED", "message": str(exc)}

    if actual_key_id != passport.signature.key_id:
        return {"status": "KEY_NOT_TRUSTED", "message": "Trusted public key does not match passport signer."}

    # Verify the exact payload bytes found in the file, not a re-serialized model.
    raw_payload = raw["payload"]
    if not verify_payload(raw_payload, passport.signature.value, trusted_key):
        return {"status": "SIGNATURE_INVALID", "message": "Ed25519 signature verification failed."}

    try:
        descriptor = detect_dataset(dataset_root)
        current = build_inventory(descriptor.root, hash_files=True)
    except (LetheError, OSError, ValueError) as exc:
        return {"status": "MODIFIED", "message": f"Cannot reproduce dataset inventory: {exc}"}

    expected = {item.path: (item.size_bytes, item.sha256) for item in passport.payload.files}
    observed = {item.path: (item.size_bytes, item.sha256) for item in current}
    missing = sorted(set(expected) - set(observed))
    added = sorted(set(observed) - set(expected))
    changed = sorted(path for path in set(expected) & set(observed) if expected[path] != observed[path])
    if missing or added or changed:
        return {
            "status": "MODIFIED",
            "missing_files": missing,
            "added_files": added,
            "changed_files": changed,
        }
    inspection = passport.payload.inspection
    report_verified = False
    if report_path is not None:
        try:
            actual_report_hash = hash_file(report_path)
        except OSError as exc:
            return {"status": "REPORT_MISMATCH", "message": f"Cannot read report: {exc}"}
        if inspection.report_sha256 != actual_report_hash:
            return {
                "status": "REPORT_MISMATCH",
                "message": "The supplied report does not match the report hash in the passport.",
            }
        report_verified = True
    return {
        "status": "INTACT",
        "passport_id": passport.payload.passport_id,
        "files_verified": len(expected),
        "signer_key_id": actual_key_id,
        "inspection_status": inspection.status,
        "inspection_overall": inspection.summary.overall if inspection.summary else None,
        "report_verified": report_verified,
        "message": "Signature and dataset file inventory are valid. This is not a privacy or consent certification.",
    }
