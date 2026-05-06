from __future__ import annotations

from typing import Any

from anything2md.markdown import render_qmd_document
from anything2md.types import ConversionMode, ConversionRequest, ConversionResult, MarkdownMetadata


def convert_document(request: ConversionRequest) -> ConversionResult:
    source_path = request.source_path
    if not source_path.exists():
        raise FileNotFoundError(f"Source file does not exist: {source_path}")
    if not source_path.is_file():
        raise ValueError(f"Source path is not a file: {source_path}")

    if request.mode is ConversionMode.STANDARD:
        return _convert_with_pymupdf4llm(request)
    if request.mode is ConversionMode.ADVANCED:
        return _convert_with_docling(request)
    raise ValueError(f"Unsupported conversion mode: {request.mode}")


def _convert_with_pymupdf4llm(request: ConversionRequest) -> ConversionResult:
    import pymupdf
    import pymupdf4llm

    document = pymupdf.open(request.source_path)
    try:
        raw_pages = pymupdf4llm.to_markdown(document, page_chunks=True)
    finally:
        document.close()

    pages = _pages_from_pymupdf4llm(raw_pages)
    metadata = MarkdownMetadata.from_path(
        request.source_path,
        converter=ConversionMode.STANDARD.value,
        page_count=len(pages),
        knowledge_base=request.knowledge_base,
    )
    markdown = render_qmd_document(metadata, pages)
    return ConversionResult(markdown=markdown, metadata=metadata, pages=pages)


def _convert_with_docling(request: ConversionRequest) -> ConversionResult:
    from docling.document_converter import DocumentConverter

    converter = DocumentConverter()
    document = converter.convert(request.source_path).document
    markdown_text = document.export_to_markdown()
    pages = (markdown_text,)
    metadata = MarkdownMetadata.from_path(
        request.source_path,
        converter=ConversionMode.ADVANCED.value,
        page_count=len(pages),
        knowledge_base=request.knowledge_base,
    )
    markdown = render_qmd_document(metadata, pages)
    return ConversionResult(markdown=markdown, metadata=metadata, pages=pages)


def _pages_from_pymupdf4llm(raw_pages: str | list[dict[str, Any]]) -> tuple[str, ...]:
    if isinstance(raw_pages, str):
        return (raw_pages,)

    pages: list[str] = []
    for page in raw_pages:
        text = page.get("text", "")
        pages.append(str(text))
    return tuple(pages)


def parse_mode(value: str) -> ConversionMode:
    try:
        return ConversionMode(value)
    except ValueError as error:
        allowed = ", ".join(mode.value for mode in ConversionMode)
        raise ValueError(f"Unsupported mode '{value}'. Expected one of: {allowed}") from error
