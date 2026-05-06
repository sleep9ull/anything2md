from __future__ import annotations

from nicegui import app

from anything2md.web import configure_reload_app

configure_reload_app()

__all__ = ["app"]
