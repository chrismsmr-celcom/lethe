# Lethe

<p align="center">
  <img src="docs/lethe-logo.svg" alt="Lethe — Cryptographic passport for robotic datasets" width="720">
</p>

**Verify the data before training the robot.**

Lethe is an open-source, local-first tool that inspects Physical AI datasets for privacy risks
and attaches **signed, verifiable evidence** about what was inspected: file integrity, a sampled
privacy scan, and provider declarations about provenance and consent.

## Status: v0.5.0 — hard-condition detection, OCR and HTML reports

`scan → passport → verify`, end to end:

- Formats: **LeRobot Dataset v3** and a generic **video folder** (`manifest.json`).
- `lethe scan`: deterministic frame sampling, face detection (YuNet ONNX when installed, otherwise offline Haar), audio-stream
  detection, sensitive container-tag detection, and bounded LeRobot Parquet inspection. The Parquet scanner checks schema labels
  and selected string patterns for contact/location/identity signals, and flags motion/control columns for review. Reports contain
  aggregate counts and column names only — never cell values or raw dataset paths.
- **v0.5.0**: robust face detection (retries on low-light-enhanced, sharpened, upscaled and rotated
  copies of a frame), per-frame **quality metrics** (low light, low contrast, blur, glare) that
  mark a video *quality-limited* so a negative result is never trusted on unusable footage,
  **OCR** for on-screen / in-scene text (offline RapidOCR, also tries a mirrored frame for
  reflections) reporting region and sensitive-pattern counts only, and a **self-contained HTML
  report** (`--html`) with optional in-browser passport signature verification.
- `lethe passport create`: signs file inventory + scan summary + declarations (Ed25519, RFC 8785).
- `lethe verify`: checks signature (against a key *you* supply), file integrity and optional report binding.

## Documentation

- [Installation and first run](docs/installation.md) — Windows, macOS, Linux, virtual environments, extras, troubleshooting and a complete first run.
- [Policies and encrypted keys](docs/policies-and-keys.md) — YAML schema, policy semantics, exit codes, encrypted Ed25519 keys and secure automation.
- [CI integration](docs/ci-integration.md) — GitHub Actions workflow template, secret handling and pipeline design.
- [Scan Report reference](docs/scan-report.md)
- [Dataset Passport reference](docs/dataset-passport.md)
- [Architecture](docs/architecture.md)
- [Limitations and trust model](docs/limitations.md)

## Try it in two minutes

    python -m venv .venv && source .venv/bin/activate     # Windows: .venv\\Scripts\\Activate.ps1
    pip install -e ".[demo]"          # media + demo extras (OpenCV, PyAV, scikit-image)

    lethe demo ./lethe-demo            # synthetic dataset: one clip with a face, one geotagged
    lethe scan ./lethe-demo/dataset -o ./out/report.json --markdown ./out/report.md
    lethe keygen -o ./keys
    lethe passport create ./lethe-demo/dataset -k ./keys/lethe-ed25519-private.pem \\
        -o ./out/passport.json --report ./out/report.json --claims ./lethe-demo/claims.json
    lethe verify ./out/passport.json ./lethe-demo/dataset \\
        -k ./keys/lethe-ed25519-public.pem --report ./out/report.json      # -> INTACT

    echo x >> ./lethe-demo/dataset/clip_plain.mp4
    lethe verify ./out/passport.json ./lethe-demo/dataset \\
        -k ./keys/lethe-ed25519-public.pem                                  # -> MODIFIED (exit 1)

Outputs (reports, passports, keys) must live **outside** the dataset directory.

## New in 0.5.0

    pip install -e ".[ocr]"                       # adds offline OCR (RapidOCR + onnxruntime)
    lethe scan ./dataset -o ./out/report.json --html ./out/report.html     # OCR runs automatically if installed
    lethe scan ./dataset --ocr off --no-robust ...                          # faster, weaker
    lethe report ./out/report.json --html ./out/report.html --passport ./out/passport.json

- The HTML page makes no network request (strict CSP) and holds no media or recognised text.
  With `--passport` it can check the Ed25519 signature in the browser against a public key you
  paste in; it never trusts the key inside the passport, and it does not check file integrity
  (use `lethe verify` for that).
- Text findings are *pattern counts* (email, phone, URL, payment card with Luhn check, ID-like,
  IP, plate-like strings). Plate detection is a heuristic on OCR text, not a plate detector.
- Measure recall on your own images: `python benchmarks/eval_faces.py ./faces --model haar`.

## Your own data

    pip install -e ".[media,parquet]"
    lethe model download yunet          # optional, one-time, checksum-verified model download
    lethe scan ./my-dataset -o ./out/report.json --interval 2 --max-frames 30

- LeRobot v3: any directory with `meta/info.json` (`codebase_version` v3.x).
- Video folder: a directory with `manifest.json` containing `{"lethe_format": "video-folder"}`.
  All `.mp4 .m4v .mov .mkv .webm .avi` files below it are scanned.
- Declarations: see `examples/claims.example.json` and pass it with `--claims`.

## Commands

    lethe inspect <dataset>            detect format and print metadata
    lethe inventory <dataset>          list files with SHA-256
    lethe scan <dataset>               sampled privacy scan -> Scan Report (--face-model auto|haar|yunet)
    lethe model download yunet         download the pinned YuNet ONNX model (MIT)
    lethe report <report.json>         render a Scan Report as Markdown
    lethe keygen                       generate an Ed25519 key pair
    lethe passport create <dataset>    sign a Dataset Passport
    lethe verify <passport> <dataset>  verify signature, files, optional report hash
    lethe schema                       print the Dataset Passport JSON Schema
    lethe demo <dir>                   generate a synthetic demo dataset

## What the results mean (read this)

- `INTACT` = valid signature under the key you supplied + files identical to the signed inventory.
  It does **not** mean the data is private, lawful, or consented.
- A scan result is **never** "clean". The best outcome is `no_detections_in_sample`: faces are
  detected on sampled frames only, by a detector with limited recall. YuNet is preferred when installed; Haar remains the offline fallback.
- Consent and provenance are **declarations by the provider**, not validated facts.
- A valid signature proves control of a key, not the identity of its holder.

See `docs/limitations.md`, `docs/scan-report.md`, and `docs/dataset-passport.md`.

The real LeRobot v3 integration test is opt-in. Run the GitHub Actions workflow
**Real LeRobot v3 integration** to download the public LIBERO spatial suite and exercise
scan, report, passport and verification against actual Parquet/MP4 files.

## Parquet privacy scope

The optional `parquet` extra installs PyArrow. On LeRobot v3 datasets, Lethe streams Parquet rows in bounded batches (default cap: 250,000 rows per file), inspects column names and selected string values, and reports aggregate match counts. `observation.state`, `action`, joint, pose and trajectory columns are marked for human review as motion/control data; they are not automatically called personal data. A capped, unreadable, or unavailable scan is reported as partial/unavailable, never as a negative result.

This is an initial signal scanner, not semantic understanding of trajectories. It does not infer a person's identity from joint values, classify numeric coordinates by themselves, or inspect point clouds, meshes, depth maps, or robot geometry.

## Not implemented yet

Speech transcription, streaming manifests for multi-TB datasets, RLDS/Open X adapters, trust registries, RFC 3161 trusted timestamping, and native remote dataset access through Hugging Face Hub or S3. CI integration is currently documented as a workflow template; Lethe does not yet ship a maintained composite GitHub Action. OCR for sampled video frames is implemented when the optional [ocr] extra is installed.

## Community and contributing

Lethe is built in the open. Contributions, feedback, bug reports, documentation improvements, and GitHub stars are welcome.

- [How to contribute](CONTRIBUTING.md)
- [Community guide](docs/community.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Report a security vulnerability](SECURITY.md)
- [Open issues](https://github.com/christopherdikesa/lethe/issues)
- [Start a discussion](https://github.com/christopherdikesa/lethe/discussions)

You can help without writing code: test the demo, clarify documentation, report reproducible issues, review privacy coverage, or suggest dataset formats. Please never upload private datasets or identifiable recordings in issues or pull requests.

## Development

    pip install -e ".[dev,demo,parquet]"
    ruff check . && pytest

Python 3.11+. Without the media extras the core (inventory, passport, verify) still works and
media tests are skipped.

## License

Apache-2.0. See LICENSE.


## CI policies and encrypted signing keys

Private Ed25519 keys generated by `lethe keygen` are encrypted with a passphrase.
The CLI prompts for a passphrase (minimum 12 characters) and confirmation. For
non-interactive automation, provide a passphrase file from a protected CI secret:

```powershell
lethe keygen --output-dir .\keys --password-file .\lethe-key-password.txt
lethe passport create .\dataset --private-key .\keys\lethe-ed25519-private.pem --password-file .\lethe-key-password.txt --output .\passport.json --report .\report.json
```

Do not commit the password file or expose it in CI logs. Prefer a secret-mounted
file with restrictive permissions. The public key remains unencrypted.

A YAML policy can turn scan results into a deterministic CI gate. Start from
[`examples/policy.yaml`](examples/policy.yaml):

```powershell
lethe scan .\dataset --policy .\examples\policy.yaml --output .\report.json --markdown .\report.md
```

The policy evaluation (name, pass/fail, and rule violations) is embedded in the
JSON scan report. Exit code `4` means the policy failed; exit code `2` means
the policy file or scan could not be processed. If a passport is created with
`--report`, its report hash binds this policy evaluation into the signed
passport. Policy checks only the sampled evidence in the report: they do not
turn sampling into exhaustive inspection or legal/privacy certification.
