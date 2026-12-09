# Lethe

**Privacy, provenance and consent verification for Physical AI datasets.**

Lethe is an open-source, local-first tool designed to inspect datasets used to train robots and attach verifiable evidence about their contents, integrity, provenance, and consent declarations.

> Verify the data before training the robot.

## Project status

**Early development — v0.1.0.** The repository currently contains the initial Python package scaffold and design documents. Dataset inspection, privacy scanners, report generation, passport signing, and verification are not implemented yet.

## Current scope

- First dataset target: **LeRobot Dataset v3**.
- Local processing; dataset media is not uploaded to a service.
- Machine-readable inspection reports.
- SHA-256 dataset inventory and Ed25519-signed Dataset Passports.
- Explicit separation between cryptographic evidence and consent/provenance declarations.

## Non-goals

Lethe does not certify legal compliance, guarantee complete anonymization, or independently prove that consent was genuinely obtained. A valid signature proves control of a signing key, not the real-world identity or authority of its holder.

## Development

Requires Python 3.11 or newer.

```bash
git clone https://github.com/chrismsmr-celcom/lethe.git
cd lethe
python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

python -m pip install -e ".[dev]"
lethe version
pytest
```

## Documentation

- [Architecture](docs/architecture.md)
- [Limitations and trust model](docs/limitations.md)

## License

Apache-2.0. See [LICENSE](LICENSE).
