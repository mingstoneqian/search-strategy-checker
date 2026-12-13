"""Command line interface: search-check."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checker import check_strategies, normalize_db


def _load(path: Path) -> dict:
    if path.is_dir():
        strategies = {}
        for f in sorted(path.glob("*.txt")):
            if normalize_db(f.stem):
                strategies[f.stem] = f.read_text(encoding="utf-8")
        concepts_file = path / "concepts.json"
        data: dict = {"title": path.name, "strategies": strategies}
        if concepts_file.exists():
            data.update(json.loads(concepts_file.read_text(encoding="utf-8")))
            data["strategies"] = strategies
        return data
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="search-check",
        description="PRESS-style checks for systematic review search strategies "
                    "(PubMed, Embase, CENTRAL, CINAHL, Web of Science, "
                    "ClinicalTrials.gov).")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="Check strategies in a JSON file or a "
                                     "directory of <database>.txt files")
    c.add_argument("input", help="JSON file or directory")
    c.add_argument("--format", choices=["md", "json"], default="md")
    c.add_argument("--output", "-o", help="Write report to this file")
    c.add_argument("--no-fail", action="store_true",
                   help="Exit 0 even when errors are found")
    args = p.parse_args(argv)

    data = _load(Path(args.input))
    report = check_strategies(data)
    text = (json.dumps(report.to_dict(), indent=2) if args.format == "json"
            else report.to_markdown())
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {args.output}: {report.errors} error(s), "
              f"{report.warnings} warning(s)")
    else:
        print(text)
    return 0 if (report.passed or args.no_fail) else 1


if __name__ == "__main__":
    sys.exit(main())
