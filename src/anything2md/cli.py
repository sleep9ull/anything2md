from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from anything2md.converters import convert_document, parse_mode
from anything2md.types import ConversionRequest


def main() -> None:
    parser = argparse.ArgumentParser(prog="anything2md")
    subparsers = parser.add_subparsers(dest="command", required=True)

    web_parser = subparsers.add_parser("web", help="Start the NiceGUI web application")
    web_parser.add_argument(
        "--reload",
        action="store_true",
        help="Reload the web app when source files change",
    )
    web_parser.set_defaults(handler=_run_web)

    convert_parser = subparsers.add_parser("convert", help="Convert one document to Markdown")
    convert_parser.add_argument("source", type=Path)
    convert_parser.add_argument("--mode", choices=["standard", "advanced"], default="standard")
    convert_parser.add_argument("--knowledge-base", default="default")
    convert_parser.add_argument("--output", type=Path)
    convert_parser.set_defaults(handler=_run_convert)

    args = parser.parse_args()
    args.handler(args)


def _run_web(args: argparse.Namespace) -> None:
    if args.reload:
        os.environ.setdefault("ANYTHING2MD_RELOAD_MODULE", "1")
        if not _running_from_module_entrypoint():
            os.execv(sys.executable, [sys.executable, "-m", "anything2md", *sys.argv[1:]])

    from anything2md.web import run

    run(reload=args.reload)


def _run_convert(args: argparse.Namespace) -> None:
    request = ConversionRequest(
        source_path=args.source,
        mode=parse_mode(args.mode),
        knowledge_base=args.knowledge_base,
    )
    result = convert_document(request)
    if args.output is None:
        print(result.markdown)
        return

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(result.markdown, encoding="utf-8")


def _running_from_module_entrypoint() -> bool:
    entrypoint = Path(sys.argv[0])
    return entrypoint.name == "__main__.py" and entrypoint.parent.name == "anything2md"
