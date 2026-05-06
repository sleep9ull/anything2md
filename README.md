# anything2md

[English](README.md) | [中文](README.zh-CN.md)

Convert mainstream documents into QMD-compatible Markdown for knowledge-base ingestion.

anything2md is a local-first document conversion tool. The current web UI supports
uploading a source document, previewing the original PDF, converting it with a selected
parser, and reviewing the generated Markdown before using it in a knowledge base.

## Features

- `standard` mode: PDF-first conversion through `pymupdf4llm`.
- `advanced` mode: richer document conversion through `docling`.
- FastAPI + NiceGUI web entrypoint.
- QMD-compatible YAML front matter and stable page markers such as `<!-- page: 1 -->`.

## Development

Install dependencies and run the local web app with `uv`:

```bash
uv sync
uv run anything2md web
```

Open the app at <http://localhost:8080/>.

For UI development with automatic reload:

```bash
uv run anything2md web --reload
```

Useful checks:

```bash
uv run pytest
uv run ruff check .
uv run pyright
```

## License

This repository's own source code is licensed under the GNU Affero General Public
License v3.0 only. See [LICENSE](LICENSE).

This license choice is intentional and conservative because the `standard` conversion
path depends on PyMuPDF4LLM and PyMuPDF, which are available under AGPL v3 or separate
Artifex commercial licenses. If you distribute this application, host it for others, or
build a proprietary product from it, review the AGPL obligations and obtain commercial
licenses from Artifex where required.

For private local use, you still need to respect upstream package licenses, but this
project is designed to avoid committing uploaded documents, converted outputs, model
weights, or third-party package files into the repository.

## Third-party licensing notes

This section is not legal advice. It records the upstream license facts that are most
relevant to this project as of May 5, 2026.

- PyMuPDF4LLM: dual licensed under GNU AGPL v3 or an Artifex commercial license.
  Official package page: <https://pypi.org/project/pymupdf4llm/>.
- PyMuPDF / MuPDF: AGPL or commercial licensing. MuPDF's documentation states that
  AGPL compliance can require releasing source code for systems built with it.
  Official license page: <https://mupdf.readthedocs.io/en/latest/license.html>.
- PyMuPDF Layout: current PyMuPDF4LLM releases install `pymupdf-layout` as a dependency.
  Its PyPI metadata lists a dual license of PolyForm Noncommercial or Artifex Commercial
  License, and it is not an open-source license. Official package page:
  <https://pypi.org/project/pymupdf-layout/>.
- Docling: MIT licensed. Its README also notes that individual model usage may be
  governed by the original model/package licenses. Official package page:
  <https://pypi.org/project/docling/>.

Practical guidance:

- Open-source GitHub release: keep this project under AGPL-3.0-only, include this
  README and LICENSE, and do not vendor third-party wheels, model weights, or sample
  copyrighted documents.
- Personal/local use: use your own documents or documents you have rights to process;
  do not publish converted Markdown if the source document license does not allow it.
- Commercial/proprietary use: do not assume the dependency set is safe for closed-source
  use. Check PyMuPDF4LLM, PyMuPDF, MuPDF, PyMuPDF Layout, Docling, and model/OCR
  dependency licenses, and obtain commercial licenses where needed.

## Content copyright

anything2md converts documents supplied by the user. The generated Markdown may still
contain copyrighted content from the source document. You are responsible for ensuring
that you have the right to upload, convert, store, publish, or index each document.
