"""Command-line companion: `songfinder-cli identify` and `songfinder-cli sources`."""

from __future__ import annotations

import argparse
import asyncio
import sys
from typing import Any, TextIO

from .audio.base import DEFAULT_DESKTOP, DEFAULT_MIC, Recorder
from .recognition.session import listen_and_identify

SHORTCUTS = {"desktop": DEFAULT_DESKTOP, "mic": DEFAULT_MIC}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="songfinder-cli", description="Identify the song playing on this computer.")
    sub = parser.add_subparsers(dest="command", required=True)
    identify = sub.add_parser("identify", help="listen and identify the song that is playing")
    identify.add_argument("--source", default="desktop", help="'desktop' (default), 'mic' or a source id from 'sources'")
    identify.add_argument("--audd-token", default="", help="AudD API token used as a backup recognizer")
    sub.add_parser("sources", help="list audio sources")
    return parser


def run(argv: list[str], backend: Any = None, service: Any = None, out: TextIO = sys.stdout) -> int:
    args = _parser().parse_args(argv)
    if backend is None:
        from .audio import get_backend

        backend = get_backend()

    if args.command == "sources":
        for source in backend.sources():
            print(f"{source.kind:8} {source.id}\n         {source.name}", file=out)
        return 0

    if service is None:
        from .recognition.service import build_service

        service = build_service(args.audd_token)
    source_id = SHORTCUTS.get(args.source, args.source)
    recorder = Recorder(lambda: backend.open(source_id))
    recorder.start()

    def progress(phase: str, seconds: float) -> None:
        text = f"Listening… {seconds:4.1f}s" if phase == "listening" else "Searching…        "
        print(f"\r{text}", end="", file=out, flush=True)

    try:
        result = asyncio.run(listen_and_identify(recorder, service, on_progress=progress))
    finally:
        recorder.stop()
    print("\r" + " " * 24 + "\r", end="", file=out)

    if result.status != "match":
        print(result.message or result.status, file=out)
        return 2 if result.status == "error" else 1

    track = result.track
    print(f"{track.title} — {track.artist}", file=out)
    details = " · ".join(x for x in (track.album, track.year, track.genre) if x)
    if details:
        print(details, file=out)
    for name, url in track.links.items():
        print(f"  {name:12} {url}", file=out)
    similar = asyncio.run(service.similar(track))
    if similar:
        print("\nSimilar songs:", file=out)
        for item in similar:
            print(f"  • {item.title} — {item.artist}", file=out)
    return 0


def main() -> None:
    sys.exit(run(sys.argv[1:]))


if __name__ == "__main__":
    main()
