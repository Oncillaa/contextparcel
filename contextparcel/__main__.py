"""No-network command-line interface."""
import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .report_html import html_report
from .core import collect, ParcelError, MAX_FILE, MAX_BUNDLE


def write_output(dest, bundle, manifest, html=False):
    # Exclusive creation; previous parcels and inputs cannot be replaced.
    dest.mkdir(mode=0o700, exist_ok=False)
    with (dest / "context.md").open("x", encoding="utf-8", newline="\n") as out:
        out.write(bundle)
    with (dest / "manifest.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(manifest, out, indent=2, ensure_ascii=False)
        out.write("\n")
    if html:
        with (dest / "report.html").open("x", encoding="utf-8", newline="\n") as out:
            out.write(html_report(manifest))


def main(argv=None):
    cli = argparse.ArgumentParser(description="Prepare an explicit, local file selection for manual review.")
    cli.add_argument("--version", action="version", version=__version__)
    cli.add_argument("--root", required=True, help="directory anchor (no symlinks or '..' segments)")
    cli.add_argument("--file", action="append", default=[], help="relative source path; repeat to select multiple")
    cli.add_argument("--allowlist", help="relative .txt file of selected paths, one per line")
    cli.add_argument("--out", type=Path, required=True, help="new directory for context.md and manifest.json")
    cli.add_argument("--html", action="store_true", help="also create a local metadata-only report.html")
    cli.add_argument("--max-file", type=int, default=MAX_FILE, help=f"per-file byte limit (1–{MAX_FILE})")
    cli.add_argument("--max-bundle", type=int, default=MAX_BUNDLE, help=f"Markdown byte limit (1024–{MAX_BUNDLE})")
    args = cli.parse_args(argv)
    try:
        bundle, manifest = collect(args.root, args.file, args.allowlist, args.max_file, args.max_bundle)
        write_output(args.out, bundle, manifest, args.html)
    except ParcelError as exc:
        print(f"contextparcel: {exc}", file=sys.stderr)
        return 2
    except FileExistsError:
        print("contextparcel: output already exists; choose a NEW directory", file=sys.stderr)
        return 2
    except OSError:
        print("contextparcel: filesystem error; discard any incomplete new output", file=sys.stderr)
        return 2
    print(f"ContextParcel | {manifest['included']} included | {manifest['skipped']} skipped | "
          f"{manifest['bundle_bytes']} Markdown bytes")
    for item in manifest["files"]:
        if item["status"] == "skipped":
            print(f"  selection {item['selection']}: skipped ({item['reason']})")
    print("Review context.md and manifest.json before sharing. Nothing has been uploaded.")
    return int(manifest["skipped"] > 0)


if __name__ == "__main__":
    sys.exit(main())
