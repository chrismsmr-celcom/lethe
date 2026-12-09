"""Command-line interface for Lethe."""

import typer

from lethe import __version__

app = typer.Typer(
    name="lethe",
    help="Inspect privacy, provenance, and consent evidence for Physical AI datasets.",
    no_args_is_help=True,
)


@app.command()
def version() -> None:
    """Print the installed Lethe version."""
    typer.echo(__version__)


if __name__ == "__main__":
    app()
