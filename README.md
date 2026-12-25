![ContextParcel — Oncilla Digital Archive, illustrative cover](docs/brand/cover.jpg)

**[Interactive sample report](https://oncillaa.github.io/contextparcel/index.html)** · **[Download release v0.1.0](https://github.com/Oncillaa/contextparcel/releases/tag/v0.1.0)** · [CI tests](https://github.com/Oncillaa/contextparcel/actions/workflows/test.yml)

# ContextParcel
### Select precisely. Review locally. Share deliberately.
[Русский](README.ru.md) · Python 3.10+ · Linux/macOS/WSL · MIT · no runtime dependencies

Prepare a small context file for a coding assistant without asking an AI tool to ingest a whole checkout. ContextParcel reads only explicitly named files, conservatively flags possible credentials, and emits a Markdown parcel plus a transparent manifest. **No AI calls, upload, telemetry, git operation or remote service.**

| Your explicit selection | ContextParcel | Reviewable artifacts |
|---|---|---|
| `src/main.py`, `README.md`, `settings.ini` | Path checks → type checks → redaction → byte budget | `context.md`, `manifest.json` |

## Visual review

![ContextParcel rendering a real local selection manifest](docs/screenshot.png)

[Mobile screenshot](docs/screenshot-mobile.png) · [Download the standalone HTML demo](docs/demo-report.html)

The interactive Included/Skipped filters and summary counters come directly from the generated manifest. The screenshot uses only invented example files and two deliberately skipped selections. The HTML never opens the source files or embeds the collected Markdown; it exposes only manifest metadata, without raw contents or credentials. **Always review the original outputs before sharing.**

## Quick start
Run from the checkout using Python on Linux, macOS or **WSL** on Windows. The source does not need installation.

```sh
python3 -m contextparcel --root examples/demo --allowlist allowlist.txt --out parcel-demo --html
```

Open `parcel-demo/context.md`. Three files are included, and the synthetic credential-like assignment in `settings.ini` is replaced by a marker. Review the corresponding manifest and open `parcel-demo/report.html` in a browser to inspect file status and masking counts without network access. The optional `--html` flag does not change `context.md`, `manifest.json`, or exit codes. The displayed paths and counts are manifest metadata; review before sharing that report too. No data leaves your machine.

To reproduce the screenshot, add `--file docs.pdf --file secrets.txt` and choose a different, new output directory. Both names are synthetic skipped selections, so the command exits with code 1 and still writes the report.

## Your own project
```sh
python3 -m contextparcel --root ./my-project --file README.md --file src/main.py --out parcel-review
```

Repeat `--file`, or supply a relative, UTF-8 `.txt` allowlist inside the root with one path per line. Blank lines and lines beginning with `#` are ignored. These selections may be combined. No recursive traversal or globbing occurs. Each component must start with an ASCII letter or digit and contain only letters, digits, dot, underscore or hyphen. Use slash separators, with no empty, hidden, dot, or parent-traversal components. Filenames are limited by design; aliases are not resolved. Root and its explicit directory chain must be real directories, not symlinks.

* **Safe selection:** descriptor-relative reading uses no-follow directory/file flags; skips symlinks, hardlinks, filesystem changes across devices, nonregular files, duplicate paths and observed in-read modifications. Use only a stable, trusted local working tree; this is not a sandbox against hostile concurrent filesystem manipulation.
* **Conservative filtering:** common credential names, hidden entries, unsupported extensions, known certificate/key files, non-UTF-8 data and disallowed control characters are excluded. Typical API-key/token/password assignments, Cookie and Set-Cookie headers, and recognized token-like strings are replaced **line by line**, not retained in reports. Recognized private key/certificate blocks and likely multiline credential assignments (including more deeply indented continuation lines) cause entire files to be skipped.
* **Bounds:** up to 128 selections; 256 KiB source bytes per file and 2 MiB Markdown by default, configurable downward with `--max-file` and `--max-bundle` (minimum 1024 bytes for bundle). Entries beyond the budget are skipped in selection order.
* **Manifest:** paths, included/skipped status, reason, redaction counts and SHA-256 of normalized and redacted UTF-8 content **only**. Invalid or sensitive selections are identified by their position, without echoing their paths. The original source is unchanged.

### Review before sending
This tool does **not** make a privacy guarantee. Pattern detection misses custom credentials, encoded values, proprietary information, personal data and some multiline values; binary-looking text can also pass UTF-8 checks. There are intentional false positives. Do not select files you know contain sensitive data. Carefully inspect **both** outputs before copying them into another service. Nothing uploads automatically. Markdown file contents are indented and marked as untrusted data; that does not make them safe AI instructions.

The secure backend requires POSIX descriptor-relative APIs. Native Windows fails closed; use WSL for local projects. The program refuses existing output directories instead of replacing their contents; use a new directory within an existing trusted parent. Exit codes: **0** every selected file included; **1** one or more skipped (partial parcel still written); **2** input, usage, or filesystem error (discard incomplete output).

## Why explicit context?
In the [2026 Stack Overflow Developer Survey's context-management data](https://survey.stackoverflow.co/2026/knowledge/data/context-work), 34.7% of respondents to that question reported selecting AI inputs file by file. Its [information-control question](https://survey.stackoverflow.co/2026/knowledge/data/know-agent-trust) recorded 44.8% choosing exactly what they provide. This suggests that controlled, reviewable selection is a useful workflow to explore, not proof of demand for this specific tool.

## Tests
```sh
python3 -m unittest discover -s tests -v
```
Tests use invented local fixtures and temporary directories. No third-party libraries or service keys.
