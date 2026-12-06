"""Dev-server live reload: no uvicorn deadlock, in-process HMR, route rescan."""

import os
from pathlib import Path

import pytest

from nextpy.cli import _dev_uvicorn_kwargs
from nextpy.core.component_router import ComponentRouter
from nextpy.server.app import NextPyApp, _hmr_close_all, _hmr_signal_all


def test_dev_uvicorn_does_not_wait_on_open_connections(tmp_path):
    kwargs = _dev_uvicorn_kwargs(
        tmp_path, host="127.0.0.1", port=8000, reload=True, app_dir=str(tmp_path)
    )
    assert kwargs.get("timeout_graceful_shutdown") == 0
    assert kwargs["reload"] is True
    excludes = " ".join(kwargs["reload_excludes"])
    assert "pages" in excludes
    assert "public" in excludes
    includes = kwargs["reload_includes"]
    assert "main.py" in includes
    # Scaffolded apps without a vendored framework must not watch every *.py
    # (that restarts the worker on every page save and deadlocks SSE).
    if not (tmp_path / ".nextpy_framework").exists():
        assert "*.py" not in includes


def test_hmr_client_waits_for_server_before_reload():
    script = NextPyApp._HMR_SCRIPT
    assert "waitThenReload" in script
    assert "EventSource" in script
    assert "/__nextpy/hmr" in script
    assert "window.location.reload" in script
    assert "fetch(" in script


def test_hmr_snapshot_skips_pycache_and_db(tmp_path):
    root = tmp_path / "pages"
    root.mkdir()
    (root / "index.py").write_text("def handler(): return 'ok'\n")
    cache = root / "__pycache__"
    cache.mkdir()
    (cache / "index.cpython-312.pyc").write_bytes(b"x")
    (root / "app.db").write_text("not-sql")
    snap = NextPyApp._hmr_snapshot(root)
    assert "index.py" in snap
    assert not any("__pycache__" in key for key in snap)
    assert not any(key.endswith(".db") for key in snap)


def test_scan_pages_rescan_does_not_duplicate_routes(tmp_path):
    pages = tmp_path / "pages"
    pages.mkdir()
    (pages / "index.py").write_text("def handler():\n    return 'home'\n")
    router = ComponentRouter(pages_dir=str(pages))
    router.scan_pages()
    first = len(router.routes)
    (pages / "about.py").write_text("def handler():\n    return 'about'\n")
    router.scan_pages()
    paths = [r.path for r in router.routes]
    assert first >= 1
    assert len(paths) == len(set(paths))
    assert any("about" in p for p in paths)


def test_hmr_helpers_are_safe_without_a_running_loop():
    _hmr_signal_all()
    _hmr_close_all()


def test_reload_routes_picks_up_new_page(tmp_path, monkeypatch):
    pages = tmp_path / "pages"
    pages.mkdir()
    (pages / "index.py").write_text(
        "def handler():\n    return '<h1>home</h1>'\n"
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DEVELOPMENT", "false")
    app = NextPyApp(pages_dir=str(pages), debug=False)
    before = len(getattr(app.router, "routes", []))
    (pages / "hello.py").write_text(
        "def handler():\n    return '<h1>hello</h1>'\n"
    )
    app.reload_routes()
    after = len(getattr(app.router, "routes", []))
    assert after >= before
    paths = [r.path for r in app.router.routes]
    assert any("hello" in p for p in paths)
