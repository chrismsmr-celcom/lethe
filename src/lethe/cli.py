"""Command-line interface for Lethe."""

import json
from pathlib import Path

import typer

from lethe import __version__
from lethe.core.errors import LetheError, PassportError
from lethe.crypto.signing import generate_keypair
from lethe.dataset import detect_dataset
from lethe.inventory import build_inventory
from lethe.passport import create_passport, verify_passport

app = typer.Typer(
    name="lethe",
    help="Inspect privacy, provenance, and consent evidence for Physical AI datasets.",
    no_args_is_help=True,
)
passport_app = typer.Typer(help="Create and manage signed Dataset Passports.")
app.add_typer(passport_app, name="passport")


@app.command()
def version() -> None:
    """Print the installed Lethe version."""
    typer.echo(__version__)


@app.command()
def inspect(dataset: Path) -> None:
    """Detect a supported dataset and print its metadata summary as JSON."""
    try:
        descriptor = detect_dataset(dataset)
    except LetheError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    typer.echo(json.dumps(descriptor.to_dict(), indent=2, sort_keys=True))


@app.command()
def inventory(
    dataset: Path,
    hash_files: bool = typer.Option(True, "--hash/--no-hash", help="Compute SHA-256 for each file."),
) -> None:
    """List dataset files and optionally compute SHA-256 digests."""
    try:
        descriptor = detect_dataset(dataset)
        entries = build_inventory(descriptor.root, hash_files=hash_files)
    except (LetheError, OSError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    payload = {
        "dataset": descriptor.to_dict(),
        "file_count": len(entries),
        "total_size_bytes": sum(entry.size_bytes for entry in entries),
        "files": [entry.to_dict() for entry in entries],
    }
    typer.echo(json.dumps(payload, indent=2, sort_keys=True))


@app.command()
def keygen(
    output_dir: Path = typer.Option(Path("./lethe-keys"), "--output-dir", "-o"),  # noqa: B008
) -> None:
    """Generate a local Ed25519 key pair. Keep the private key secret."""
    private_path = output_dir / "lethe-ed25519-private.pem"
    public_path = output_dir / "lethe-ed25519-public.pem"
    try:
        key_id = generate_keypair(private_path, public_path)
    except PassportError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    typer.echo(json.dumps({
        "private_key": str(private_path),
        "public_key": str(public_path),
        "key_id": key_id,
        "warning": "The private key is unencrypted. Store it securely and never commit it.",
    }, indent=2))


@passport_app.command("create")
def passport_create(
    dataset: Path,
    private_key: Path = typer.Option(..., "--private-key", "-k"),  # noqa: B008
    output: Path = typer.Option(Path("lethe-passport.json"), "--output", "-o"),  # noqa: B008
    report: Path | None = typer.Option(None, "--report", help="Optional existing inspection report to hash."),  # noqa: B008
    claims: Path | None = typer.Option(None, "--claims", help="Optional JSON file with provenance and consent declarations."),  # noqa: B008
) -> None:
    """Create a signed passport for a dataset."""
    try:
        resolved_dataset = dataset.expanduser().resolve(strict=True)
        resolved_output = output.expanduser().resolve()
        if resolved_output == resolved_dataset or resolved_dataset in resolved_output.parents:
            raise PassportError("Passport output must be outside the dataset directory")
        result = create_passport(dataset, private_key, report_path=report, claims_path=claims)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    except (LetheError, OSError, ValueError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    typer.echo(f"Created Dataset Passport: {output}")
    typer.echo(f"Passport ID: {result.payload.passport_id}")


@app.command()
def schema() -> None:
    """Print the JSON Schema for the current Dataset Passport contract."""
    from lethe.passport.models import DatasetPassport

    typer.echo(json.dumps(DatasetPassport.model_json_schema(), indent=2, sort_keys=True))


@app.command()
def verify(
    passport_file: Path,
    dataset: Path,
    public_key: Path = typer.Option(..., "--pubkey", "-k"),  # noqa: B008
) -> None:
    """Verify passport signature and compare the dataset file inventory."""
    result = verify_passport(passport_file, dataset, public_key)
    typer.echo(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "INTACT":
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
