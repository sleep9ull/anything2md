from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path


class ConversionMode(StrEnum):
    STANDARD = "standard"
    ADVANCED = "advanced"


@dataclass(frozen=True)
class ConversionRequest:
    source_path: Path
    mode: ConversionMode = ConversionMode.STANDARD
    knowledge_base: str = "default"


@dataclass(frozen=True)
class MarkdownMetadata:
    title: str
    source_file: str
    source_type: str
    converter: str
    created_at: datetime
    page_count: int
    knowledge_base: str

    @classmethod
    def from_path(
        cls,
        source_path: Path,
        *,
        converter: str,
        page_count: int,
        knowledge_base: str,
    ) -> MarkdownMetadata:
        return cls(
            title=source_path.stem,
            source_file=source_path.name,
            source_type=source_path.suffix.lower().lstrip(".") or "unknown",
            converter=converter,
            created_at=datetime.now(UTC),
            page_count=page_count,
            knowledge_base=knowledge_base,
        )


@dataclass(frozen=True)
class ConversionResult:
    markdown: str
    metadata: MarkdownMetadata
    pages: tuple[str, ...]
