"""Development-server helpers shared by the CLI and scaffolded projects.

Scaffolded ``main.py`` files run ``uvicorn`` directly (``python main.py``),
so they need the same reload tuning as ``nextpy dev``: page/component edits
are applied in-process by the HMR watcher, only entry/config/framework
Python files restart the worker, and the restart never waits on open
SSE/WebSocket connections ("Waiting for connections to close").
"""

import inspect
from pathlib import Path
from typing import Dict

# Files whose changes restart the uvicorn worker process.
PROCESS_RELOAD_INCLUDES = (
    "main.py",
    "app.py",
    "config.py",
    "settings.py",
    ".env",
    ".env.local",
)

# Everything else is handled in-process (HMR) or must never trigger a
# restart — notably SQLite databases, which change on every request and
# would otherwise restart the worker in a loop.
PROCESS_RELOAD_EXCLUDES = (
    "*/pages/*",
    "pages/*",
    "*/components/*",
    "components/*",
    "*/templates/*",
    "templates/*",
    "*/public/*",
    "public/*",
    "*/styles/*",
    "styles/*",
    "*/scripts/*",
    "scripts/*",
    "*/static/*",
    "static/*",
    "*/__pycache__/*",
    "*/node_modules/*",
    "*/out/*",
    "*/.nextpy/*",
    "*.pyc",
    "*.pyo",
    "*.db",
    "*.sqlite",
    "*.sqlite3",
)


def dev_uvicorn_kwargs(
    project_dir: Path,
    *,
    host: str,
    port: int,
    reload: bool,
    app_dir: str,
) -> Dict:
    """Uvicorn settings that do not deadlock on live SSE/WebSocket clients.

    Page, component, template, and CSS edits are applied in-process via the
    HMR watcher. Only entry/config/framework Python files restart the worker,
    and that restart is immediate (``timeout_graceful_shutdown=0``).
    """
    kwargs: Dict = {
        "host": host,
        "port": port,
        "app_dir": app_dir,
        "log_level": "info",
        "timeout_keep_alive": 5,
    }
    try:
        from uvicorn.config import Config

        if "timeout_graceful_shutdown" in inspect.signature(Config.__init__).parameters:
            kwargs["timeout_graceful_shutdown"] = 0
    except Exception:
        pass

    if not reload:
        return kwargs

    reload_dirs = ["."]
    for name in (".nextpy_framework", "middleware", "models"):
        if (project_dir / name).exists() and name not in reload_dirs:
            reload_dirs.append(name)

    kwargs.update(
        {
            "reload": True,
            "reload_dirs": reload_dirs,
            "reload_includes": list(PROCESS_RELOAD_INCLUDES)
            + (["*.py"] if any(d != "." for d in reload_dirs) else []),
            "reload_excludes": list(PROCESS_RELOAD_EXCLUDES),
        }
    )
    return kwargs
