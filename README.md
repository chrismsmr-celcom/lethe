# Lethe

**Verify the data before training the robot.**

<p align="center">
  <img src="docs/Logo Lethe.png" alt="Lethe — cryptographic evidence for robotic datasets" width="640">
</p>

Lethe is an open-source tool for inspecting Physical AI datasets and producing **signed, verifiable evidence** about a specific dataset version.

It combines dataset inventory, sampled privacy signals, provider declarations and source-version manifests into a Dataset Passport. It is designed for robotics dataset publishers, labs and teams preparing data for model training.

> A valid passport proves that specified evidence has not changed since it was signed. It does not certify that a dataset is private, lawful, consented, safe to train on, or free of personal information.

## Try it

Requires Python 3.11+. For a local synthetic smoke test:

```bash
git clone https://github.com/christopherdikesa/lethe.git && cd lethe
python -m pip install -e ".[demo,media]"
lethe demo ./lethe-demo && lethe scan ./lethe-demo/dataset --output ./out/report.json --html ./out/report.html
```

The demo is synthetic. It checks that the pipeline runs; it is not an accuracy benchmark.

For a signed passport, generate a key pair, create the passport and verify it against the public key you trust:

```bash
lethe keygen --output-dir ./keys
lethe passport create ./my-dataset --private-key ./keys/lethe-ed25519-private.pem --report ./out/report.json --output ./out/passport.json
lethe verify ./out/passport.json ./my-dataset --pubkey ./keys/lethe-ed25519-public.pem --report ./out/report.json
```

The private-key command prompts for a passphrase. Keep the private key and passphrase separate. Keep reports, passports and keys outside the dataset directory.

## What Lethe inspects

- **Dataset structure and integrity** — LeRobot Dataset v3 and a generic video-folder format; SHA-256 inventory of files.
- **Sampled privacy signals** — face detection (YuNet when installed, otherwise Haar), OCR text-pattern counts, audio-stream and sensitive container-tag detection.
- **LeRobot tabular data** — optional bounded Parquet inspection of schema labels and selected string patterns; motion/control columns are flagged for review.
- **Quality limitations** — low light, blur, low contrast and other conditions can mark footage quality-limited instead of treating a negative sample as clean.
- **Provider declarations** — provenance and consent claims can be included, but are not independently established by Lethe.
- **Source provenance** — optional version-pinned downloads and detached manifests for Hugging Face Hub, S3 and Supabase Storage. A source manifest can be cryptographically bound into the signed passport.

Optional features are installed separately:

```bash
pip install -e ".[media,parquet]"     # video and Parquet inspection
pip install -e ".[ocr]"               # offline OCR
pip install -e ".[hub]"               # Hugging Face Hub
pip install -e ".[s3]"                # S3-compatible storage
pip install -e ".[timestamp]"         # RFC 3161 timestamps
```

## What a passport proves — and what it does not

| Evidence | What verification establishes | What it does not establish |
|---|---|---|
| Ed25519 signature | The signed payload matches the signature under the public key supplied by the verifier. | The real-world identity, authority or trustworthiness of the key holder. |
| Dataset inventory | Current files match the signed SHA-256 inventory. | Dataset correctness, quality or safety. |
| Scan report binding | The exact report bytes and dataset binding match the passport. | Exhaustive detection or absence of sensitive content. |
| Source manifest binding | The detached manifest is the one committed to by the signed passport. | That the storage provider or original uploader is honest. |
| Consent and provenance | The provider's declarations are preserved in signed form. | That those declarations are true or legally sufficient. |

A scan result is never a proof of absence. Face detection operates on sampled frames and has limited recall; OCR and metadata checks also have coverage limits. A negative result means only that the configured checks did not detect a signal in the inspected sample. Read [Limitations and trust model](docs/limitations.md) before relying on a result.

## Dataset sources

Lethe supports version-pinned retrieval and verification for:

- [Hugging Face Hub](docs/huggingface-hub.md)
- [S3](docs/s3-datasets.md)
- [Supabase Storage](docs/supabase-storage.md)

Pinning a source version makes the input reproducible. It does not independently validate the dataset's collection context, licensing or consent.

## Documentation

- [Installation and first run](docs/installation.md) — Windows, macOS, Linux and troubleshooting.
- [Scan Report reference](docs/scan-report.md)
- [Customer-facing dataset assessments](docs/assessment-reports.md)
- [Dataset Passport reference](docs/dataset-passport.md)
- [Policies and encrypted keys](docs/policies-and-keys.md)
- [CI integration](docs/ci-integration.md)
- [Architecture](docs/architecture.md)
- [Limitations and trust model](docs/limitations.md)

## Commands

```text
lethe inspect <dataset>              Detect format and print metadata
lethe inventory <dataset>            Build a SHA-256 file inventory
lethe scan <dataset>                 Run sampled privacy checks
lethe report <report.json>           Render a Scan Report
lethe assessment <report.json>       Create a recipient-specific assessment page
lethe keygen                         Generate an encrypted Ed25519 key pair
lethe passport create <dataset>      Create a signed Dataset Passport
lethe verify <passport> <dataset>    Verify signature and file inventory
lethe passport timestamp <passport>  Obtain detached RFC 3161 evidence
lethe hub download / verify          Retrieve and verify a pinned Hub revision
lethe s3 download / verify           Retrieve and verify pinned object versions
lethe supabase download / verify     Retrieve and verify exact Storage versions
lethe schema                         Print the Dataset Passport JSON Schema
lethe demo <directory>               Generate a synthetic demo dataset
```

## Development

```bash
pip install -e ".[dev,demo,parquet]"
ruff check .
pytest
```

Python 3.11+. Media, OCR, Parquet, timestamping and storage-provider integrations are optional extras.

## Project status

Lethe is under active development. The real LeRobot v3 integration test is opt-in; run the GitHub Actions workflow **Real LeRobot v3 integration** to exercise the pipeline against a public dataset.

Not implemented: a maintained trust registry for publisher keys, speech transcription, streaming manifests for multi-terabyte datasets, and RLDS/Open X adapters. Key trust is currently established out of band: verifiers must obtain and trust public keys themselves.

## Contributing

- [Contributing guide](CONTRIBUTING.md)
- [Community guide](docs/community.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md)
- [Issues](https://github.com/christopherdikesa/lethe/issues) · [Discussions](https://github.com/christopherdikesa/lethe/discussions)

Please do not upload private datasets or identifiable recordings in issues or pull requests.

## License

Apache-2.0. See [LICENSE](LICENSE).
