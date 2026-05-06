from __future__ import annotations

from datetime import UTC, datetime

from anything2md.markdown import render_front_matter, render_qmd_document, render_pages
from anything2md.types import MarkdownMetadata
from anything2md.web import _renderable_markdown


def test_front_matter_contains_required_qmd_metadata() -> None:
    metadata = MarkdownMetadata(
        title="Sample",
        source_file="sample.pdf",
        source_type="pdf",
        converter="standard",
        created_at=datetime(2026, 5, 5, 10, 0, tzinfo=UTC),
        page_count=2,
        knowledge_base="hermes",
    )

    front_matter = render_front_matter(metadata)

    assert front_matter.startswith("---\n")
    assert front_matter.endswith("\n---")
    assert 'title: "Sample"' in front_matter
    assert 'source_file: "sample.pdf"' in front_matter
    assert 'source_type: "pdf"' in front_matter
    assert 'converter: "standard"' in front_matter
    assert 'created_at: "2026-05-05T10:00:00+00:00"' in front_matter
    assert "page_count: 2" in front_matter
    assert 'knowledge_base: "hermes"' in front_matter


def test_pages_use_stable_page_markers_and_headings() -> None:
    pages = render_pages(["First page", "Second page"])

    assert "<!-- page: 1 -->" in pages
    assert "## Page 1" in pages
    assert "First page" in pages
    assert "<!-- page: 2 -->" in pages
    assert "## Page 2" in pages
    assert "Second page" in pages


def test_qmd_document_combines_front_matter_and_pages() -> None:
    metadata = MarkdownMetadata(
        title="Sample",
        source_file="sample.pdf",
        source_type="pdf",
        converter="standard",
        created_at=datetime(2026, 5, 5, 10, 0, tzinfo=UTC),
        page_count=1,
        knowledge_base="default",
    )

    markdown = render_qmd_document(metadata, ["Body"])

    assert markdown.startswith("---\n")
    assert "\n---\n\n<!-- page: 1 -->\n\n## Page 1\n\nBody\n" in markdown


def test_renderable_markdown_renders_metadata_table_and_hides_page_comments() -> None:
    markdown = """---
title: "Sample"
source_file: "sample.pdf"
page_count: 1
---

<!-- page: 1 -->

## Page 1

Body
"""

    rendered = _renderable_markdown(markdown)

    assert "## Metadata" in rendered
    assert "| `title` | Sample |" in rendered
    assert "| `source_file` | sample.pdf |" in rendered
    assert "| `page_count` | 1 |" in rendered
    assert "<!-- page: 1 -->" not in rendered
    assert rendered.endswith("## Page 1\n\nBody")
