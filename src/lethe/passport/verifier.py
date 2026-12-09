"""Verify Dataset Passport signatures and dataset file integrity."""

import json  # noqa: I001
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from lethe.core.errors import LetheError, PassportError
from lethe.crypto.signing import load_public_key, public_key_id, verify_payload
from lethe.dataset import detect_dataset
from lethe.inventory import build_inventory
from lethe.passport.models import DatasetPassport


VerificationStatus = Literal[
    "INTACT", "MODIFIED", "SIGNATURE_INVALID", "KEY_NOT_TRUSTED", "INVALID_PASSPORT"
]


def verify_passport(
    passport_path: Path,
    dataset_root: Path,
    trusted_public_key_path: Path,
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

    payload = passport.payload.model_dump(mode="json")
    if not verify_payload(payload, passport.signature.value, trusted_key):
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
    return {
        "status": "INTACT",
        "passport_id": passport.payload.passport_id,
        "files_verified": len(expected),
        "signer_key_id": actual_key_id,
        "message": "Signature and dataset file inventory are valid. This is not a privacy or consent certification.",
    }
