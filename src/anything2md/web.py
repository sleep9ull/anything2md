from __future__ import annotations

import shutil
from pathlib import Path
from urllib.parse import quote

from nicegui import app as fastapi_app
from nicegui import run as nicegui_run
from nicegui import ui
from nicegui.events import UploadEventArguments

from anything2md.converters import convert_document, parse_mode
from anything2md.settings import settings
from anything2md.types import ConversionRequest

app = fastapi_app


def create_app() -> None:
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    if not getattr(app, "_anything2md_static_files", False):
        app.add_static_files("/uploads", settings.upload_dir)
        app.add_static_files("/outputs", settings.output_dir)
        setattr(app, "_anything2md_static_files", True)
    _install_theme()

    @ui.page("/")
    async def index() -> None:
        source_path: Path | None = None
        download_path: Path | None = None

        ui.colors(primary="#18181b", secondary="#f4f4f5", accent="#18181b")
        ui.query("body").classes("a2m-body")

        with ui.element("main").classes("a2m-shell"):
            with ui.element("header").classes("a2m-topbar"):
                with ui.row().classes("items-center gap-3"):
                    ui.label("anything2md").classes("a2m-brand")
                    ui.label("Local").classes("a2m-badge")
                ui.link(
                    "/ GITHUB",
                    "https://github.com/sleep9ull/anything2md",
                    new_tab=True,
                ).classes("a2m-topbar-link")

            with ui.element("section").classes("a2m-hero"):
                with ui.column().classes("a2m-hero-copy"):
                    ui.label("PDF to Markdown.").classes("a2m-hero-title")
                    ui.label("Upload, preview, convert.").classes("a2m-hero-subtitle")

            with ui.element("section").classes("a2m-workspace"):
                with ui.element("section").classes("a2m-panel a2m-control-panel"):
                    with ui.row().classes("a2m-control-header"):
                        with ui.column().classes("a2m-control-copy"):
                            ui.label("Conversion").classes("a2m-section-title")
                        status = ui.label("Waiting for upload").classes("a2m-status")

                    async def show_pdf_preview(upload_path: Path) -> None:
                        pdf_empty.visible = False
                        pdf_pages.visible = True
                        pdf_pages.clear()
                        try:
                            page_urls = await nicegui_run.io_bound(
                                _render_pdf_preview_pages, upload_path
                            )
                        except Exception as error:  # pragma: no cover - visual fallback
                            pdf_pages.visible = False
                            pdf_empty.visible = True
                            pdf_empty_kicker.text = "PDF"
                            pdf_empty_title.text = "Preview failed"
                            pdf_empty_copy.text = f"PDF preview could not be rendered: {error}"
                            return

                        with pdf_pages:
                            for page_url in page_urls:
                                ui.image(page_url).classes("a2m-pdf-page-image")
                        pdf_pages.update()

                    def show_empty_pdf_preview() -> None:
                        pdf_pages.clear()
                        pdf_pages.visible = False
                        pdf_empty.visible = True
                        pdf_empty_kicker.text = "PDF"
                        pdf_empty_title.text = "Upload a PDF"
                        pdf_empty_copy.text = (
                            "The original file will render in this panel before conversion."
                        )

                    def show_unsupported_preview(upload_path: Path) -> None:
                        pdf_pages.clear()
                        pdf_pages.visible = False
                        pdf_empty.visible = True
                        pdf_empty_kicker.text = upload_path.suffix.lower().lstrip(".") or "file"
                        pdf_empty_title.text = upload_path.name
                        pdf_empty_copy.text = "Preview is currently available for PDF files."

                    with ui.element("div").classes("a2m-control-body"):
                        with ui.element("div").classes("a2m-upload-card"):
                            with ui.row().classes("a2m-card-heading"):
                                with ui.column().classes("gap-1"):
                                    ui.label("Source file").classes("a2m-card-title")
                                    source_meta = ui.label(
                                        "PDF preview is available immediately after upload."
                                    ).classes("a2m-muted")
                                upload_status = ui.label("No file").classes("a2m-badge")

                            async def handle_upload(event: UploadEventArguments) -> None:
                                nonlocal source_path
                                upload_path = settings.upload_dir / Path(event.file.name).name
                                await event.file.save(upload_path)
                                source_path = upload_path
                                file_size = event.file.size()
                                upload_status.text = upload_path.name
                                source_meta.text = (
                                    f"{_format_file_size(file_size)} saved for conversion"
                                )
                                source_preview_name.text = upload_path.name
                                selected_file_name.text = upload_path.name
                                selected_file_meta.text = (
                                    f"{upload_path.suffix.lower().lstrip('.').upper() or 'FILE'} "
                                    f"/ {_format_file_size(file_size)}"
                                )
                                selected_file.visible = True
                                if upload_path.suffix.lower() == ".pdf":
                                    await show_pdf_preview(upload_path)
                                else:
                                    show_unsupported_preview(upload_path)
                                status.text = "Ready to convert"
                                convert_button.enable()

                            with ui.element("div").classes("a2m-upload-shell"):
                                uploader = ui.upload(
                                    on_upload=handle_upload,
                                    auto_upload=True,
                                    label="Drop files here",
                                ).props(
                                    "accept=.pdf,.docx,.pptx,.xlsx flat bordered"
                                ).classes("a2m-upload")
                                with ui.row().classes("a2m-selected-file") as selected_file:
                                    with ui.column().classes("gap-1 min-w-0"):
                                        selected_file_name = ui.label("").classes(
                                            "a2m-selected-file-name"
                                        )
                                        selected_file_meta = ui.label("").classes(
                                            "a2m-selected-file-meta"
                                        )
                                    ui.button(
                                        icon="close",
                                        on_click=lambda: reset_workspace(),
                                    ).props("flat round dense").classes(
                                        "a2m-selected-file-remove"
                                    )
                            selected_file.visible = False

                        with ui.element("div").classes("a2m-settings-card"):
                            with ui.column().classes("a2m-settings-fields"):
                                ui.label("Settings").classes("a2m-card-title")
                                mode = ui.toggle(
                                    {"standard": "Standard", "advanced": "Advanced"},
                                    value="standard",
                                    on_change=lambda: sync_parser_meta(),
                                ).props(
                                    "toggle-color=white text-color=grey-7 "
                                    "toggle-text-color=dark unelevated no-caps"
                                ).classes("a2m-segmented")

                                knowledge_base = ui.input(
                                    "Knowledge base",
                                    value=settings.default_knowledge_base,
                                ).classes("a2m-input")

                            with ui.column().classes("a2m-settings-footer"):
                                with ui.row().classes("a2m-actions"):
                                    convert_button = ui.button(
                                        "Convert",
                                        icon="play_arrow",
                                        on_click=lambda: handle_convert(),
                                    ).props("unelevated no-caps").classes("a2m-primary")
                                    convert_button.disable()
                                    ui.button(
                                        "Clear",
                                        icon="close",
                                        on_click=lambda: reset_workspace(),
                                    ).props("flat no-caps").classes("a2m-secondary")

                                with ui.element("div").classes("a2m-progress-slot"):
                                    progress = ui.linear_progress(value=0).classes("a2m-progress")
                                    progress.visible = False

                    with ui.element("div").classes("a2m-meta-list"):
                        parser_meta = ui.label(_parser_meta_text("standard"))
                        page_meta = ui.label("Pages: not converted")
                        output_meta = ui.label("Output: not written")

                with ui.element("section").classes("a2m-preview-grid"):
                    with ui.element("div").classes("a2m-panel a2m-source-preview"):
                        with ui.row().classes("items-center justify-between w-full"):
                            ui.label("Original PDF").classes("a2m-section-title")
                            source_preview_name = ui.label("No source").classes("a2m-badge")
                        with ui.element("div").classes("a2m-pdf-frame"):
                            with ui.column().classes("a2m-pdf-empty") as pdf_empty:
                                pdf_empty_kicker = ui.label("PDF").classes("a2m-pdf-kicker")
                                pdf_empty_title = ui.label("Upload a PDF").classes("a2m-pdf-title")
                                pdf_empty_copy = ui.label(
                                    "The original file will render in this panel before conversion."
                                ).classes("a2m-pdf-copy")
                            pdf_pages = ui.column().classes("a2m-pdf-pages")
                            pdf_pages.visible = False

                    with ui.element("div").classes("a2m-panel a2m-markdown-preview"):
                        with ui.row().classes("items-center justify-between w-full"):
                            ui.label("Converted Markdown").classes("a2m-section-title")
                            with ui.row().classes("items-center gap-2"):
                                download_button = ui.button(
                                    "Download",
                                    icon="download",
                                    on_click=lambda: handle_download(),
                                ).props("flat no-caps").classes(
                                    "a2m-download a2m-download-disabled"
                                )
                                download_button.disable()
                                markdown_view = ui.toggle(
                                    {"source": "Source", "preview": "Preview"},
                                    value="source",
                                    on_change=lambda: sync_markdown_view(),
                                ).props(
                                    "toggle-color=white text-color=grey-7 "
                                    "toggle-text-color=dark unelevated no-caps"
                                ).classes("a2m-view-toggle")
                                markdown_state = ui.label("Empty").classes("a2m-badge")
                        markdown_preview = ui.textarea().props("readonly autogrow").classes(
                            "a2m-markdown-box"
                        )
                        markdown_preview.value = _empty_markdown_preview()
                        markdown_rendered = ui.markdown(
                            _renderable_markdown(_empty_markdown_preview())
                        ).classes(
                            "a2m-markdown-rendered"
                        )
                        markdown_rendered.visible = False

            with ui.element("footer").classes("a2m-footer"):
                ui.label(
                    "Copyright 2026 sleep9ull. anything2md source code is released "
                    "under AGPL-3.0-only."
                ).classes("a2m-footer-primary")
                ui.label(
                    "Open source and upstream licenses: FastAPI, NiceGUI, and Docling are "
                    "open-source projects; Docling is MIT licensed. PyMuPDF4LLM and PyMuPDF "
                    "are AGPL/commercial licensed. PyMuPDF Layout is "
                    "noncommercial/commercial licensed."
                ).classes("a2m-footer-secondary")

        async def handle_convert() -> None:
            nonlocal download_path
            if source_path is None:
                status.text = "Upload a document first"
                return

            progress.visible = True
            progress.value = 0.35
            status.text = "Converting"
            convert_button.disable()
            sync_parser_meta()

            try:
                request = ConversionRequest(
                    source_path=source_path,
                    mode=parse_mode(str(mode.value)),
                    knowledge_base=knowledge_base.value or settings.default_knowledge_base,
                )
                result = await nicegui_run.io_bound(convert_document, request)
            except Exception as error:  # pragma: no cover - visible UI boundary
                progress.visible = False
                status.text = f"Conversion failed: {error}"
                convert_button.enable()
                return

            output_path = settings.output_dir / f"{source_path.stem}.qmd"
            output_path.write_text(result.markdown, encoding="utf-8")
            download_path = output_path
            download_button.enable()
            download_button.classes(remove="a2m-download-disabled")
            markdown_preview.value = result.markdown
            markdown_rendered.set_content(_renderable_markdown(result.markdown))
            markdown_state.text = "Ready"
            sync_markdown_view()
            page_meta.text = f"Pages: {result.metadata.page_count}"
            output_meta.text = f"Output: {output_path}"
            progress.value = 1
            progress.visible = False
            status.text = "Converted"
            convert_button.enable()

        def handle_download() -> None:
            if download_path is None:
                status.text = "Convert a document before downloading"
                return
            ui.download.file(
                download_path,
                filename=download_path.name,
                media_type="text/markdown; charset=utf-8",
            )

        def reset_workspace() -> None:
            nonlocal download_path, source_path
            source_path = None
            download_path = None
            uploader.reset()
            upload_status.text = "No file"
            source_meta.text = "PDF preview is available immediately after upload."
            selected_file.visible = False
            selected_file_name.text = ""
            selected_file_meta.text = ""
            markdown_preview.value = _empty_markdown_preview()
            markdown_rendered.set_content(_renderable_markdown(_empty_markdown_preview()))
            download_button.disable()
            download_button.classes(add="a2m-download-disabled")
            markdown_view.value = "source"
            sync_markdown_view()
            markdown_state.text = "Empty"
            source_preview_name.text = "No source"
            show_empty_pdf_preview()
            sync_parser_meta()
            page_meta.text = "Pages: not converted"
            output_meta.text = "Output: not written"
            progress.visible = False
            status.text = "Waiting for upload"
            convert_button.disable()

        def sync_parser_meta() -> None:
            parser_meta.text = _parser_meta_text(str(mode.value))

        def sync_markdown_view() -> None:
            show_preview = markdown_view.value == "preview"
            markdown_preview.visible = not show_preview
            markdown_rendered.visible = show_preview


def run_app(*, reload: bool = False) -> None:
    create_app()
    if reload:
        import nicegui.ui_run as nicegui_ui_run

        nicegui_ui_run.APP_IMPORT_STRING = "anything2md.web_reload:app"
    ui.run(host=settings.host, port=settings.port, title=settings.app_name, reload=reload)


def run(*, reload: bool = False) -> None:
    run_app(reload=reload)


def configure_reload_app() -> None:
    create_app()
    if not app.config.has_run_config:
        app.config.add_run_config(
            reload=True,
            title=settings.app_name,
            viewport="width=device-width, initial-scale=1",
            favicon=None,
            dark=False,
            language="en-US",
            binding_refresh_interval=0.1,
            reconnect_timeout=3.0,
            message_history_length=1000,
            tailwind=True,
            unocss=None,
            prod_js=True,
            show_welcome_message=True,
            markdown=False,
        )


def _empty_markdown_preview() -> str:
    return (
        "---\n"
        'title: ""\n'
        'source_file: ""\n'
        'source_type: ""\n'
        'converter: ""\n'
        'created_at: ""\n'
        "page_count: 0\n"
        'knowledge_base: ""\n'
        "---\n\n"
        "<!-- page: 1 -->\n\n"
        "## Page 1\n"
    )


def _renderable_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    metadata: list[tuple[str, str]] = []
    if lines and lines[0].strip() == "---":
        for index, line in enumerate(lines[1:], start=1):
            if line.strip() == "---":
                metadata = _parse_front_matter(lines[1:index])
                lines = lines[index + 1 :]
                break

    visible_lines = [
        line for line in lines if not line.strip().startswith("<!-- page:")
    ]
    body = "\n".join(visible_lines).strip()
    sections = [_metadata_table(metadata)] if metadata else []
    if body:
        sections.append(body)
    return "\n\n".join(sections) or "_No rendered Markdown yet._"


def _parse_front_matter(lines: list[str]) -> list[tuple[str, str]]:
    metadata: list[tuple[str, str]] = []
    for line in lines:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata.append((key.strip(), _clean_front_matter_value(value.strip())))
    return metadata


def _clean_front_matter_value(value: str) -> str:
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return value


def _metadata_table(metadata: list[tuple[str, str]]) -> str:
    rows = ["## Metadata", "", "| Field | Value |", "| --- | --- |"]
    rows.extend(
        f"| `{_escape_table_cell(key)}` | {_escape_table_cell(value) or '-'} |"
        for key, value in metadata
    )
    return "\n".join(rows)


def _escape_table_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|")


def _format_file_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(value)}B"
            return f"{value:.1f}{unit}"
        value /= 1024
    return f"{value:.1f}GB"


def _parser_meta_text(mode: str) -> str:
    engine = {"advanced": "docling", "standard": "pymupdf4llm"}.get(mode, "unknown")
    return f"Parser: {mode} / {engine}"


def _render_pdf_preview_pages(source_path: Path) -> list[str]:
    import pymupdf

    preview_dir = settings.upload_dir / f"{source_path.stem}.preview"
    if preview_dir.exists():
        shutil.rmtree(preview_dir)
    preview_dir.mkdir(parents=True, exist_ok=True)

    page_urls: list[str] = []
    with pymupdf.open(source_path) as document:
        for page_index in range(document.page_count):
            page = document.load_page(page_index)
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4), alpha=False)
            page_path = preview_dir / f"page-{page_index + 1:03}.png"
            pixmap.save(page_path)
            page_urls.append(_upload_static_url(page_path))
    return page_urls


def _upload_static_url(upload_path: Path) -> str:
    relative_path = upload_path.relative_to(settings.upload_dir)
    return f"/uploads/{quote(relative_path.as_posix(), safe='/')}"


def _output_static_url(output_path: Path) -> str:
    return f"/outputs/{quote(output_path.name, safe='')}"


def _install_theme() -> None:
    ui.add_css(
        """
        :root {
            --a2m-bg: #fafafa;
            --a2m-fg: #09090b;
            --a2m-muted: #71717a;
            --a2m-border: #e4e4e7;
            --a2m-panel: #ffffff;
            --a2m-soft: #f4f4f5;
            --a2m-primary: #18181b;
            --a2m-primary-fg: #ffffff;
            --a2m-ring: rgba(24, 24, 27, 0.16);
        }

        .a2m-body {
            background:
                linear-gradient(to right, rgba(228, 228, 231, 0.55) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(228, 228, 231, 0.55) 1px, transparent 1px),
                var(--a2m-bg);
            background-size: 48px 48px;
            color: var(--a2m-fg);
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
                "Segoe UI", sans-serif;
        }

        .a2m-body .bg-primary {
            background: var(--a2m-primary) !important;
        }

        .a2m-body .text-primary {
            color: var(--a2m-primary) !important;
        }

        .a2m-body .nicegui-content {
            align-items: stretch !important;
        }

        .a2m-shell {
            box-sizing: border-box;
            min-height: 100svh;
            padding: 24px;
            width: 100%;
        }

        .a2m-topbar {
            align-items: center;
            animation: a2m-enter 420ms ease both;
            display: flex;
            justify-content: space-between;
            margin: 0 auto;
            max-width: 1320px;
            width: 100%;
        }

        .a2m-brand {
            font-size: 15px;
            font-weight: 650;
            letter-spacing: 0;
        }

        .a2m-badge {
            align-items: center;
            background: var(--a2m-soft);
            border: 1px solid var(--a2m-border);
            border-radius: 999px;
            color: #3f3f46;
            display: inline-flex;
            font-size: 12px;
            font-weight: 500;
            height: 24px;
            padding: 0 10px;
        }

        .a2m-topbar-link,
        .a2m-muted {
            color: var(--a2m-muted);
            font-size: 13px;
            line-height: 1.6;
        }

        .a2m-topbar-link {
            font-family: var(--a2m-mono);
            letter-spacing: 0;
            text-decoration: none;
            text-transform: uppercase;
        }

        .a2m-topbar-link:hover {
            color: var(--a2m-fg);
        }

        .a2m-hero {
            animation: a2m-enter 520ms ease 60ms both;
            margin: 54px auto 28px;
            max-width: 1320px;
            width: 100%;
        }

        .a2m-hero-copy {
            max-width: 760px;
        }

        .a2m-hero-title {
            color: var(--a2m-fg);
            font-size: clamp(38px, 6vw, 76px);
            font-weight: 700;
            letter-spacing: 0;
            line-height: 0.96;
        }

        .a2m-hero-subtitle {
            color: #52525b;
            font-size: 16px;
            line-height: 1.7;
            margin-top: 18px;
            max-width: 660px;
        }

        .a2m-workspace {
            animation: a2m-enter 560ms ease 120ms both;
            display: grid;
            gap: 16px;
            grid-template-columns: minmax(0, 1fr);
            margin: 0 auto;
            max-width: 1320px;
            width: 100%;
        }

        .a2m-footer {
            animation: a2m-enter 560ms ease 160ms both;
            border-top: 1px solid var(--a2m-border);
            color: var(--a2m-muted);
            display: grid;
            gap: 6px;
            margin: 24px auto 0;
            max-width: 1320px;
            padding: 16px 0 6px;
            width: 100%;
        }

        .a2m-footer-primary {
            color: #3f3f46;
            font-size: 12px;
            line-height: 1.6;
        }

        .a2m-footer-secondary {
            color: var(--a2m-muted);
            font-size: 11px;
            line-height: 1.6;
            max-width: 920px;
        }

        .a2m-panel {
            background: var(--a2m-panel);
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
        }

        .a2m-control-panel {
            display: grid;
            gap: 16px;
            padding: 18px;
        }

        .a2m-control-header {
            align-items: flex-start;
            border-bottom: 1px solid var(--a2m-border);
            display: flex;
            justify-content: space-between;
            padding-bottom: 14px;
            width: 100%;
        }

        .a2m-control-copy {
            display: grid;
            gap: 8px;
            min-width: 0;
        }

        .a2m-control-body {
            display: grid;
            gap: 16px;
            grid-template-columns: minmax(420px, 1.18fr) minmax(320px, 0.82fr);
            min-width: 0;
            width: 100%;
        }

        .a2m-upload-card,
        .a2m-settings-card {
            align-content: start;
            background: #fcfcfc;
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            display: grid;
            gap: 14px;
            min-width: 0;
            padding: 16px;
        }

        .a2m-settings-card {
            align-content: stretch;
            grid-template-rows: auto 1fr auto;
            gap: 12px;
            padding-bottom: 14px;
        }

        .a2m-settings-fields {
            display: grid;
            gap: 12px;
            width: 100%;
        }

        .a2m-settings-footer {
            align-self: end;
            display: grid;
            gap: 8px;
            grid-row: 3;
            width: 100%;
        }

        .a2m-card-heading {
            align-items: flex-start;
            display: flex;
            justify-content: space-between;
            width: 100%;
        }

        .a2m-card-title {
            color: var(--a2m-fg);
            font-size: 13px;
            font-weight: 650;
            letter-spacing: 0;
        }

        .a2m-section-title {
            color: var(--a2m-fg);
            font-size: 16px;
            font-weight: 650;
            letter-spacing: 0;
        }

        .a2m-segmented {
            background: #f4f4f5;
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            display: flex;
            min-height: 38px;
            padding: 2px;
            width: 100%;
        }

        .a2m-segmented .q-btn-group {
            display: flex;
            width: 100%;
        }

        .a2m-segmented .q-btn {
            background: transparent !important;
            border-radius: 6px;
            color: #52525b;
            flex: 1 1 0;
            font-size: 12px;
            font-weight: 500;
            justify-content: center;
            min-height: 32px;
            padding: 0 12px;
            text-transform: none;
        }

        .a2m-segmented .q-btn__content {
            align-items: center !important;
            display: flex !important;
            height: 100%;
            justify-content: center !important;
            line-height: 1;
            min-height: 0;
            padding-top: 1px;
        }

        .a2m-segmented .q-btn__content .block {
            line-height: 1;
        }

        .a2m-segmented .q-btn::before,
        .a2m-segmented .q-btn::after {
            background: transparent !important;
            box-shadow: none !important;
            opacity: 0 !important;
        }

        .a2m-segmented .q-btn:hover {
            color: var(--a2m-fg);
        }

        .a2m-segmented .q-btn[aria-pressed="true"],
        .a2m-segmented .q-btn.q-btn--active,
        .a2m-segmented .q-btn.bg-primary,
        .a2m-body .a2m-segmented .q-btn[aria-pressed="true"],
        .a2m-body .a2m-segmented .q-btn.q-btn--active,
        .a2m-body .a2m-segmented .q-btn.bg-primary {
            background: #ffffff !important;
            background-color: #ffffff !important;
            border: 1px solid rgba(228, 228, 231, 0.9);
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
            color: var(--a2m-fg) !important;
        }

        .a2m-segmented .q-btn[aria-pressed="true"] .q-btn__content,
        .a2m-segmented .q-btn.q-btn--active .q-btn__content,
        .a2m-segmented .q-btn.bg-primary .q-btn__content {
            color: var(--a2m-fg) !important;
        }

        .a2m-view-toggle {
            background: #f4f4f5;
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            display: flex;
            min-height: 34px;
            padding: 2px;
        }

        .a2m-view-toggle .q-btn {
            background: transparent !important;
            border-radius: 6px;
            color: #52525b;
            font-size: 12px;
            font-weight: 500;
            min-height: 28px;
            min-width: 72px;
            padding: 0 12px;
            text-transform: none;
        }

        .a2m-view-toggle .q-btn__content {
            align-items: center !important;
            display: flex !important;
            height: 100%;
            justify-content: center !important;
            line-height: 1;
            min-height: 0;
        }

        .a2m-view-toggle .q-btn__content .block {
            line-height: 1;
        }

        .a2m-view-toggle .q-btn::before,
        .a2m-view-toggle .q-btn::after {
            background: transparent !important;
            box-shadow: none !important;
            opacity: 0 !important;
        }

        .a2m-view-toggle .q-btn[aria-pressed="true"],
        .a2m-view-toggle .q-btn.q-btn--active,
        .a2m-view-toggle .q-btn.bg-primary,
        .a2m-body .a2m-view-toggle .q-btn[aria-pressed="true"],
        .a2m-body .a2m-view-toggle .q-btn.q-btn--active,
        .a2m-body .a2m-view-toggle .q-btn.bg-primary {
            background: #ffffff !important;
            background-color: #ffffff !important;
            border: 1px solid rgba(228, 228, 231, 0.9);
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
            color: var(--a2m-fg) !important;
        }

        .a2m-view-toggle .q-btn[aria-pressed="true"] .q-btn__content,
        .a2m-view-toggle .q-btn.q-btn--active .q-btn__content,
        .a2m-view-toggle .q-btn.bg-primary .q-btn__content {
            color: var(--a2m-fg) !important;
        }

        .a2m-download {
            align-items: center;
            background: #ffffff !important;
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            color: #3f3f46 !important;
            display: inline-flex;
            font-size: 12px;
            height: 32px;
            justify-content: center;
            padding: 0 10px;
            text-decoration: none;
        }

        .a2m-download .q-icon {
            font-size: 16px;
            margin-right: 6px;
        }

        .a2m-download-disabled {
            color: #a1a1aa !important;
            cursor: default;
            pointer-events: none;
        }

        .a2m-input .q-field__control,
        .a2m-markdown-box .q-field__control {
            border-radius: 8px;
        }

        .a2m-input .q-field__control::before,
        .a2m-markdown-box .q-field__control::before {
            border-color: var(--a2m-border);
        }

        .a2m-upload-shell {
            position: relative;
            width: 100%;
        }

        .a2m-upload {
            background: #ffffff;
            border: 2px dashed #d4d4d8 !important;
            border-radius: 12px;
            box-shadow: none !important;
            min-height: 180px;
            min-width: 0;
            overflow: visible;
            position: relative;
            transition: background 160ms ease, border-color 160ms ease, box-shadow 160ms ease;
            width: 100%;
        }

        .a2m-upload .q-uploader__header {
            align-items: center;
            background: transparent !important;
            border-radius: 10px;
            color: var(--a2m-fg) !important;
            cursor: default;
            display: grid;
            min-height: 176px;
            padding: 24px;
            place-items: center;
            text-align: center;
        }

        .a2m-upload .q-uploader__header-content {
            align-items: center;
            display: grid;
            gap: 12px;
            justify-items: center;
            width: 100%;
        }

        .a2m-upload .q-uploader__header-content .flex.flex-center {
            align-items: center;
            display: grid !important;
            gap: 12px;
            grid-template-areas:
                "action"
                "copy";
            justify-items: center;
            width: 100%;
        }

        .a2m-upload .q-uploader__header-content .col.column {
            align-items: center;
            display: grid;
            gap: 5px;
            grid-area: copy;
            justify-items: center;
            min-width: 0;
        }

        .a2m-upload .q-uploader__title {
            color: var(--a2m-fg);
            font-size: 14px;
            font-weight: 650;
            letter-spacing: 0;
            line-height: 1.35;
        }

        .a2m-upload .q-uploader__title::after {
            color: var(--a2m-muted);
            content: "PDF, DOCX, PPTX, XLSX";
            display: block;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 12px;
            font-weight: 400;
            line-height: 1.5;
            margin-top: 5px;
        }

        .a2m-upload .q-uploader__subtitle {
            color: var(--a2m-muted) !important;
            display: block;
            font-size: 12px;
            font-weight: 400;
            height: 0;
            line-height: 0;
            overflow: hidden;
        }

        .a2m-upload .q-uploader__add-trigger,
        .a2m-upload .q-uploader__header-content .flex.flex-center > a.q-btn {
            align-items: center;
            background: var(--a2m-soft) !important;
            border: 1px solid var(--a2m-border);
            border-radius: 10px;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
            color: #27272a !important;
            cursor: pointer;
            display: inline-flex !important;
            grid-area: action;
            height: 48px !important;
            justify-content: center;
            margin: 0 !important;
            min-height: 48px !important;
            min-width: 56px !important;
            opacity: 1 !important;
            padding: 0 !important;
            position: relative !important;
            text-transform: none !important;
            width: 56px !important;
            z-index: 4;
        }

        .a2m-upload
            .q-uploader__header-content
            .flex.flex-center
            > a.q-btn
            .q-btn__content::before {
            background: #27272a;
            content: "";
            display: block;
            height: 28px;
            mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 13v8'/%3E%3Cpath d='m8 17 4-4 4 4'/%3E%3Cpath d='M4 14.9A7 7 0 1 1 15.7 8H17.5a4.5 4.5 0 0 1 2.5 8.2'/%3E%3C/svg%3E")
                center / contain no-repeat;
            width: 28px;
            -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 13v8'/%3E%3Cpath d='m8 17 4-4 4 4'/%3E%3Cpath d='M4 14.9A7 7 0 1 1 15.7 8H17.5a4.5 4.5 0 0 1 2.5 8.2'/%3E%3C/svg%3E")
                center / contain no-repeat;
        }

        .a2m-upload .q-uploader__add-trigger .q-icon,
        .a2m-upload .q-uploader__header-content .flex.flex-center > a.q-btn .q-icon {
            display: none !important;
        }

        .a2m-upload .q-uploader__header-content .flex.flex-center > a.q-btn::before,
        .a2m-upload .q-uploader__header-content .flex.flex-center > a.q-btn::after {
            display: none !important;
        }

        .a2m-upload .q-uploader__header-content .flex.flex-center > a.q-btn .q-btn__content {
            align-items: center;
            display: flex;
            font-size: 0;
            height: 100%;
            justify-content: center;
            text-transform: none !important;
            width: 100%;
        }

        .a2m-upload .q-uploader__add-trigger:hover,
        .a2m-upload .q-uploader__header-content .flex.flex-center > a.q-btn:hover {
            background: #ffffff !important;
            border-color: #a1a1aa;
        }

        .a2m-upload input[type="file"] {
            cursor: pointer;
        }

        .a2m-upload .q-uploader__list {
            display: none;
        }

        .a2m-upload:hover {
            background: #fcfcfc;
            border-color: #a1a1aa !important;
            box-shadow: 0 0 0 3px rgba(24, 24, 27, 0.06) !important;
        }

        .a2m-selected-file {
            align-items: center;
            background: #ffffff;
            border: 2px dashed #d4d4d8;
            border-radius: 12px;
            bottom: 0;
            display: flex;
            gap: 16px;
            inset: 0;
            justify-content: space-between;
            min-height: 180px;
            padding: 24px 28px;
            pointer-events: none;
            position: absolute;
            top: 0;
            width: 100%;
            z-index: 5;
        }

        .a2m-selected-file-name {
            color: var(--a2m-fg);
            font-size: 14px;
            font-weight: 600;
            line-height: 1.4;
            overflow-wrap: anywhere;
        }

        .a2m-selected-file-meta {
            color: var(--a2m-muted);
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 12px;
            line-height: 1.4;
        }

        .a2m-selected-file-remove {
            background: #f4f4f5 !important;
            border: 1px solid var(--a2m-border);
            color: #18181b;
            flex: 0 0 auto;
            height: 34px;
            pointer-events: auto;
            width: 34px;
        }

        .a2m-selected-file-remove .q-icon {
            font-size: 18px;
        }

        .a2m-actions {
            display: grid;
            gap: 10px;
            grid-template-columns: 1fr auto;
            width: 100%;
        }

        .a2m-primary {
            background: var(--a2m-primary) !important;
            border-radius: 8px;
            color: var(--a2m-primary-fg) !important;
            height: 38px;
            min-width: 150px;
            transition: transform 150ms ease, box-shadow 150ms ease;
        }

        .a2m-primary:hover {
            box-shadow: 0 8px 22px rgba(24, 24, 27, 0.16);
            transform: translateY(-1px);
        }

        .a2m-primary.disabled,
        .a2m-primary[aria-disabled="true"] {
            background: #d4d4d8 !important;
            box-shadow: none;
            color: #ffffff !important;
            transform: none;
        }

        .a2m-secondary {
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            color: #3f3f46 !important;
            height: 38px;
        }

        .a2m-progress-slot {
            align-items: center;
            display: flex;
            height: 4px;
            min-height: 4px;
            width: 100%;
        }

        .a2m-progress {
            color: var(--a2m-primary);
            height: 4px;
            margin-top: 0;
            min-height: 4px;
            width: 100%;
        }

        .a2m-status {
            align-items: center;
            background: var(--a2m-soft);
            border: 1px solid var(--a2m-border);
            border-radius: 999px;
            color: #3f3f46;
            display: inline-flex;
            font-size: 12px;
            height: 28px;
            padding: 0 12px;
        }

        .a2m-meta-list {
            border-top: 1px solid var(--a2m-border);
            color: var(--a2m-muted);
            display: grid;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 12px;
            gap: 8px;
            grid-column: 1 / -1;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            padding-top: 14px;
        }

        .a2m-preview-grid {
            display: grid;
            gap: 16px;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            min-width: 0;
            width: 100%;
        }

        .a2m-source-preview,
        .a2m-markdown-preview {
            display: flex;
            flex-direction: column;
            gap: 14px;
            min-width: 0;
            padding: 18px;
        }

        .a2m-pdf-frame {
            background: #f7f7f8;
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            flex: 1;
            min-height: 680px;
            overflow: visible;
            width: 100%;
        }

        .a2m-pdf-pages {
            align-items: stretch;
            display: flex;
            gap: 14px;
            padding: 14px;
            width: 100%;
        }

        .a2m-pdf-page-image {
            background: #ffffff;
            border: 1px solid var(--a2m-border);
            border-radius: 4px;
            box-shadow: 0 1px 0 rgba(24, 24, 27, 0.04);
            overflow: hidden;
            width: 100%;
        }

        .a2m-pdf-page-image .q-img,
        .a2m-pdf-page-image img {
            display: block;
            width: 100%;
        }

        .a2m-pdf-empty {
            align-content: center;
            display: grid;
            gap: 10px;
            min-height: 680px;
            padding: 28px;
        }

        .a2m-pdf-kicker {
            color: var(--a2m-muted);
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 12px;
            text-transform: uppercase;
        }

        .a2m-pdf-title {
            color: var(--a2m-fg);
            font-size: 28px;
            font-weight: 700;
            letter-spacing: 0;
            line-height: 1.1;
        }

        .a2m-pdf-copy {
            color: var(--a2m-muted);
            font-size: 13px;
            line-height: 1.6;
            max-width: 320px;
        }

        .a2m-markdown-box,
        .a2m-markdown-rendered {
            flex: 1;
            min-height: 680px;
            width: 100%;
        }

        .a2m-markdown-box textarea {
            color: #18181b;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 12px;
            line-height: 1.65;
            min-height: 660px;
            resize: vertical;
            white-space: pre;
        }

        .a2m-markdown-rendered {
            background: #ffffff;
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            color: #18181b;
            line-height: 1.7;
            overflow: auto;
            padding: 24px;
        }

        .a2m-markdown-rendered h1,
        .a2m-markdown-rendered h2,
        .a2m-markdown-rendered h3 {
            color: var(--a2m-fg);
            font-weight: 650;
            letter-spacing: 0;
            line-height: 1.2;
            margin: 1.2em 0 0.5em;
        }

        .a2m-markdown-rendered h2 {
            font-size: 20px;
        }

        .a2m-markdown-rendered p,
        .a2m-markdown-rendered li {
            color: #3f3f46;
            font-size: 14px;
        }

        .a2m-markdown-rendered pre,
        .a2m-markdown-rendered code {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        }

        .a2m-markdown-rendered pre {
            background: #f4f4f5;
            border: 1px solid var(--a2m-border);
            border-radius: 8px;
            overflow: auto;
            padding: 12px;
        }

        @keyframes a2m-enter {
            from {
                opacity: 0;
                transform: translateY(10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @media (max-width: 1020px) {
            .a2m-control-body,
            .a2m-workspace,
            .a2m-preview-grid {
                grid-template-columns: 1fr;
            }

            .a2m-meta-list {
                grid-template-columns: 1fr;
            }

            .a2m-hero {
                margin-top: 38px;
            }
        }

        @media (max-width: 640px) {
            .a2m-shell {
                padding: 16px;
            }

            .a2m-topbar {
                align-items: flex-start;
                gap: 8px;
                flex-direction: column;
            }

            .a2m-control-header,
            .a2m-card-heading {
                gap: 10px;
                flex-direction: column;
            }

            .a2m-hero-title {
                font-size: 38px;
                line-height: 1.02;
            }

            .a2m-markdown-box,
            .a2m-markdown-rendered,
            .a2m-pdf-frame,
            .a2m-pdf-empty {
                min-height: 360px;
            }

            .a2m-markdown-box textarea {
                min-height: 340px;
                height: 340px;
            }
        }
        """,
        shared=True,
    )
