# Dataset Passport v0.3.0

## Purpose

A Dataset Passport binds a dataset inventory and selected declarations to an Ed25519
signature. It is an integrity and attribution primitive, not a privacy certification or
legal opinion.

## Envelope

The JSON document has two top-level properties: payload and signature.

- payload: versioned claims, inventory digest, path salt, opaque file identifiers and hashes.
- signature: algorithm, SHA-256 key identifier, and base64 Ed25519 signature.

The signature covers the RFC 8785 canonical JSON serialization of the payload object exactly
as stored in the file. Verification requires an external trusted public key supplied by the
verifier.

## Payload

- schema_version: currently 0.3.0. Previous 0.2.0 passports do not satisfy this schema.
- passport_id, created_at, lethe_version.
- dataset: format and selected metadata.
- inventory_algorithm and inventory_sha256.
- path_salt: report-scoped salt used to derive opaque path identifiers.
- files: salted path identifier, byte size, and SHA-256 digest for each regular file.
- inspection: optional report hash and signed summary. Raw report filenames are not copied.
- provenance and consent: explicit provider declarations, separate from cryptographic evidence.
- limitations: trust-boundary statements included in the signed payload.

Consent status defaults to unknown. It must not be promoted to declared_obtained without an
explicit provider declaration. Even then, the status remains a claim, not legal validation.

## Verification outcomes

| Status | Meaning |
| --- | --- |
| INTACT | Trusted key matches, signature verifies, and the current inventory matches the signed inventory. |
| MODIFIED | The dataset cannot be reproduced or files were added, removed, or changed. |
| REPORT_MISMATCH | The supplied report hash, inventory digest, path salt or file references do not match. |
| SIGNATURE_INVALID | The signed payload does not verify. |
| KEY_NOT_TRUSTED | The supplied public key does not match the passport signer key ID. |
| INVALID_PASSPORT | JSON or schema validation failed. |

If the passport contains a report hash but verify is run without --report, the dataset and
passport can still be INTACT, but report_verified is false and report_verification_required
is true. Supply --report to verify the report bytes and their dataset binding.

## Security notes

- Keep the private key outside the dataset and out of version control.
- Obtain the trusted public key independently. A key ID is not proof of identity.
- Path identifiers are pseudonyms, not anonymization. The salt is public to permit independent
  verification; common paths may be guessed. Do not treat this as protection against a determined
  party with knowledge of the dataset layout.
- Dataset inventory currently hashes files sequentially and stores the complete inventory in
  memory. Very large datasets need a streaming manifest design.
- Before/after inventory hashing detects most concurrent changes, but not a file changed and
  then restored byte-for-byte during the scan.
- The inventory covers regular files. Symlinks are rejected.
- A valid passport says nothing about whether the content contains faces, personal data, or
  other sensitive information.
