# Lethe v0.1 architecture

## Design constraints

- Local-first: dataset media is processed on the machine that owns the data.
- LeRobot Dataset v3 is the first supported dataset format.
- Inspection results are reports, not legal certifications.
- Cryptographic integrity proofs are kept separate from consent and provenance declarations.
- Scanners are modular and report their availability and limitations explicitly.

## Initial pipeline

1. Detect and validate the dataset format.
2. Build a deterministic inventory of dataset files.
3. Read LeRobot metadata and map video streams to episodes where possible.
4. Sample video frames according to an explicit sampling policy.
5. Run registered privacy scanners against sampled frames.
6. Produce a machine-readable inspection report.
7. Hash the dataset inventory and sign a Dataset Passport.
8. Verify the passport against the dataset and an independently trusted public key.

## Planned modules

- `dataset/`: format detection and LeRobot v3 adapter.
- `inventory/`: safe file traversal and SHA-256 hashing.
- `media/`: video decoding and frame sampling.
- `scanners/`: face, OCR, plate, and metadata scanners.
- `reporting/`: stable JSON report contract.
- `provenance/` and `consent/`: declarations and documentary references.
- `crypto/` and `passport/`: canonicalization, signing, and verification.
- `evaluation/`: ground truth, benchmark metrics, and reproducible evaluations.

This document describes the intended architecture. It does not claim that these capabilities are implemented yet.
