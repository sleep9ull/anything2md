from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from anything2md.types import MarkdownMetadata


def render_qmd_document(metadata: MarkdownMetadata, pages: Sequence[str]) -> str:
    """Render QMD-compatible Markdown with stable page boundaries."""
    front_matter = render_front_matter(metadata)
    body = render_pages(pages)
    return f"{front_matter}\n\n{body}\n"


def render_front_matter(metadata: MarkdownMetadata) -> str:
    fields = {
        "title": metadata.title,
        "source_file": metadata.source_file,
        "source_type": metadata.source_type,
        "converter": metadata.converter,
        "created_at": metadata.created_at,
        "page_count": metadata.page_count,
        "knowledge_base": metadata.knowledge_base,
    }
    lines = ["---"]
    lines.extend(f"{key}: {_yaml_value(value)}" for key, value in fields.items())
    lines.append("---")
    return "\n".join(lines)


def render_pages(pages: Sequence[str]) -> str:
    normalized_pages = list(pages) or [""]
    sections: list[str] = []
    for index, page in enumerate(normalized_pages, start=1):
        content = page.strip()
        section = f"<!-- page: {index} -->\n\n## Page {index}"
        if content:
            section = f"{section}\n\n{content}"
        sections.append(section)
    return "\n\n".join(sections)


def _yaml_value(value: str | int | datetime) -> str:
    if isinstance(value, datetime):
        return _quote(value.isoformat())
    if isinstance(value, int):
        return str(value)
    return _quote(value)


def _quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
