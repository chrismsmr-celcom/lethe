"""Command-line interface for Lethe."""

import json
from pathlib import Path

import typer

from lethe import __version__
from lethe.core.errors import LetheError
from lethe.dataset import detect_dataset
from lethe.inventory import build_inventory

app = typer.Typer(
    name="lethe",
    help="Inspect privacy, provenance, and consent evidence for Physical AI datasets.",
    no_args_is_help=True,
)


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


if __name__ == "__main__":
    app()
