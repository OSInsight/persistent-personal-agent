import json
from pathlib import Path
import sys

try:
    import typer
except ImportError:  # pragma: no cover - dependency fallback
    typer = None

try:
    from rich import print_json as rich_print_json
    from rich.console import Console
except ImportError:  # pragma: no cover - dependency fallback
    rich_print_json = None

    class Console:  # type: ignore[override]
        def print(self, message: str) -> None:
            print(message)

sys.path.append(str(Path(__file__).resolve().parents[1]))

from core.context_builder import build_context
from core.memory_writer import process_session_file

console = Console()


def print_json(data: dict) -> None:
    if rich_print_json is not None:
        rich_print_json(data=data)
    else:
        print(json.dumps(data, indent=2, ensure_ascii=False))


def run_start(intent: str) -> int:
    ctx = build_context(intent)
    print_json(data=ctx)
    return 0


def run_end(file: str) -> int:
    try:
        result = process_session_file(file)
    except FileNotFoundError as exc:
        console.print(str(exc))
        return 1

    console.print("Session processed.")
    print_json(data=result)
    return 0


if typer is not None:
    app = typer.Typer(help="Persistent Personal Agent (PPA) CLI")

    @app.command()
    def start(
        intent: str = typer.Argument(..., help="Intent keyword for context retrieval")
    ) -> None:
        """Build and print a ContextPack for a new session."""
        raise typer.Exit(code=run_start(intent))

    @app.command()
    def end(
        file: str = typer.Argument(..., help="Path to session markdown/text file")
    ) -> None:
        """Process a finished session and write memory/decision deltas."""
        raise typer.Exit(code=run_end(file))

else:
    app = None


def _fallback_main() -> int:
    argv = sys.argv
    usage = "Usage: python src/cli/ppa.py <start|end> <arg>"

    if len(argv) < 3:
        print(usage)
        return 1

    command = argv[1].strip().lower()
    arg = " ".join(argv[2:]).strip()

    if command == "start":
        return run_start(arg)
    if command == "end":
        return run_end(arg)

    print(usage)
    return 1


if __name__ == "__main__":
    if app is not None:
        app()
    else:
        raise SystemExit(_fallback_main())
