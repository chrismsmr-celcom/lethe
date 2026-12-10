import base64
import hashlib
import json
from pathlib import Path

import pytest

from lethe.core.errors import PassportError
from lethe.passport.timestamping import TIMESTAMP_SCHEMA, verify_timestamp


def test_timestamp_evidence_rejects_wrong_passport_bytes(tmp_path: Path) -> None:
    passport = tmp_path / "passport.json"
    passport.write_bytes(b'{"payload":"original"}')
    evidence = tmp_path / "passport.tsr.json"
    evidence.write_text(json.dumps({
        "schema": TIMESTAMP_SCHEMA,
        "passport_sha256": hashlib.sha256(b"different passport").hexdigest(),
        "request_nonce": "123",
        "timestamp_response_der": base64.b64encode(b"not-a-token").decode(),
    }), encoding="utf-8")

    with pytest.raises(PassportError, match="does not bind"):
        verify_timestamp(passport, evidence)


def test_timestamp_evidence_rejects_unknown_schema(tmp_path: Path) -> None:
    passport = tmp_path / "passport.json"
    passport.write_bytes(b"passport")
    evidence = tmp_path / "timestamp.json"
    evidence.write_text('{"schema":"unknown"}', encoding="utf-8")

    with pytest.raises(PassportError, match="Unsupported"):
        verify_timestamp(passport, evidence)


def test_timestamp_evidence_rejects_malformed_nonce(tmp_path: Path) -> None:
    passport = tmp_path / "passport.json"
    passport.write_bytes(b"passport")
    evidence = tmp_path / "timestamp.json"
    evidence.write_text(json.dumps({
        "schema": TIMESTAMP_SCHEMA,
        "passport_sha256": hashlib.sha256(b"passport").hexdigest(),
        "request_nonce": "not-an-integer",
        "timestamp_response_der": base64.b64encode(b"der").decode(),
    }), encoding="utf-8")

    with pytest.raises(PassportError, match="malformed"):
        verify_timestamp(passport, evidence)
