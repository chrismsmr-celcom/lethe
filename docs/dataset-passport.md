# Dataset Passport v0.1.0

## Purpose

A Dataset Passport binds a dataset file inventory and selected declarations to an Ed25519 signature. It is an integrity and attribution primitive, not a privacy certification or legal opinion.

## Envelope

The JSON document has two top-level properties: payload and signature.

- payload: the versioned claims and dataset inventory.
- signature: algorithm, SHA-256 key identifier, and base64 Ed25519 signature.

The signature covers the RFC 8785 canonical JSON serialization of the complete payload object only. The signature object is not part of the signed bytes. The public key is not embedded as a trust anchor: verification requires an external --pubkey supplied by the verifier.

## Payload

- schema_version: currently 0.1.0.
- passport_id, created_at, lethe_version.
- dataset: format and selected metadata.
- inventory_algorithm: SHA-256.
- files: sorted relative path, byte size, and SHA-256 digest for each regular file.
- inspection: optional reference and hash for a report file. An attached report is marked partial; Lethe v0.1 does not yet validate a scanner report schema.
- provenance and consent: explicit declarations, separate from cryptographic evidence.
- limitations: trust-boundary statements included in the signed payload.

Consent status defaults to unknown. It must not be promoted to declared_obtained without an explicit provider declaration. Even then, the status remains a claim, not a legal validation.

## Verification outcomes

| Status | Meaning |
| --- | --- |
| INTACT | Trusted key matches, signature verifies, and the current inventory exactly matches the signed inventory. |
| MODIFIED | The dataset cannot be reproduced or files were added, removed, or changed. |
| SIGNATURE_INVALID | The signed payload does not verify. |
| KEY_NOT_TRUSTED | The supplied public key does not match the passport signer key ID. |
| INVALID_PASSPORT | JSON or schema validation failed. |

## Security notes

- Keep the private key outside the dataset and out of version control. v0.1 key generation writes an unencrypted PEM and restricts POSIX permissions where supported; use OS-level secret storage and backups appropriate to your environment.
- Obtain the trusted public key independently. A key ID in a passport is an identifier, not proof of identity.
- Dataset inventory currently hashes files sequentially and stores the complete inventory in memory. Very large datasets will need a streaming manifest design and snapshot consistency checks before production use.
- The current implementation does not guarantee that files were unchanged during the entire scan-and-hash window. Do not treat it as a forensic-grade immutable snapshot.
- The inventory covers regular files. Symlinks are rejected.
- A valid passport says nothing about whether the content contains faces, personal data, or other sensitive information.
