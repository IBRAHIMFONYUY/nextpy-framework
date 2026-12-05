"""
NextPy lightweight migrations — zero-dependency schema versioning.

Projects keep migration files in ``./migrations/`` named ``NNNN_description.py``.
Each file may define:

    UPGRADE_SQL = ["ALTER TABLE ...", ...]      # or
    async/sync def upgrade(engine): ...          # full control
    DOWNGRADE_SQL = [...]                        # optional
    def downgrade(engine): ...                   # optional

``run_migrations(engine)`` applies pending versions in order inside a
``schema_migrations`` bookkeeping table.  Called automatically by
``init_db`` after ``create_all``; also exposed via ``nextpy migrate``.
"""

import importlib.util
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.engine import Engine

MIGRATIONS_DIR = Path("migrations")
_MIGRATION_RE = re.compile(r"^(\d+)_[A-Za-z0-9_-]+\.py$")


def _ensure_table(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "version VARCHAR(64) PRIMARY KEY, "
            "applied_at DATETIME NOT NULL)"
        ))


def _applied_versions(engine: Engine) -> set:
    _ensure_table(engine)
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT version FROM schema_migrations")).fetchall()
    return {r[0] for r in rows}


def discover_migrations(migrations_dir: Path = MIGRATIONS_DIR) -> List[Tuple[str, Path]]:
    """Return [(version, path)] sorted by numeric version."""
    if not migrations_dir.exists():
        return []
    found = []
    for f in migrations_dir.glob("*.py"):
        m = _MIGRATION_RE.match(f.name)
        if m:
            found.append((m.group(1), f))
    return sorted(found, key=lambda t: int(t[0]))


def _load_migration(path: Path):
    spec = importlib.util.spec_from_file_location(f"nextpy_migration_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _apply_one(engine: Engine, version: str, path: Path) -> None:
    module = _load_migration(path)
    with engine.begin() as conn:
        upgrade = getattr(module, "upgrade", None)
        if callable(upgrade):
            upgrade(conn)
        else:
            for stmt in getattr(module, "UPGRADE_SQL", []) or []:
                conn.execute(text(stmt))
        conn.execute(
            text("INSERT INTO schema_migrations (version, applied_at) VALUES (:v, :t)"),
            {"v": version, "t": datetime.utcnow()},
        )


def run_migrations(engine: Engine, migrations_dir: Path = MIGRATIONS_DIR) -> List[str]:
    """Apply all pending migrations. Returns list of applied versions."""
    applied = _applied_versions(engine)
    pending = [(v, p) for v, p in discover_migrations(migrations_dir) if v not in applied]
    done = []
    for version, path in pending:
        _apply_one(engine, version, path)
        done.append(version)
    return done


def migration_status(engine: Engine, migrations_dir: Path = MIGRATIONS_DIR) -> dict:
    applied = _applied_versions(engine)
    all_migs = discover_migrations(migrations_dir)
    return {
        "applied": sorted(applied),
        "pending": [v for v, _ in all_migs if v not in applied],
        "total": len(all_migs),
    }


def rollback(engine: Engine, migrations_dir: Path = MIGRATIONS_DIR) -> Optional[str]:
    """Roll back the most recently applied migration. Returns its version."""
    applied = _applied_versions(engine)
    if not applied:
        return None
    all_migs = discover_migrations(migrations_dir)
    by_version = {v: p for v, p in all_migs}
    last = max(applied, key=lambda v: int(v) if v.isdigit() else 0)
    path = by_version.get(last)
    if path is None:
        raise FileNotFoundError(f"Migration file for applied version {last} not found")
    module = _load_migration(path)
    with engine.begin() as conn:
        downgrade = getattr(module, "downgrade", None)
        if callable(downgrade):
            downgrade(conn)
        else:
            for stmt in getattr(module, "DOWNGRADE_SQL", []) or []:
                conn.execute(text(stmt))
        conn.execute(text("DELETE FROM schema_migrations WHERE version = :v"), {"v": last})
    return last


def scaffold_migration(name: str, migrations_dir: Path = MIGRATIONS_DIR) -> Path:
    """Create the next numbered migration file."""
    migrations_dir.mkdir(parents=True, exist_ok=True)
    existing = discover_migrations(migrations_dir)
    next_num = (int(existing[-1][0]) + 1) if existing else 1
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") or "migration"
    path = migrations_dir / f"{next_num:04d}_{slug}.py"
    path.write_text(
        '"""Migration %s"""\n\n'
        "# UPGRADE_SQL = [\"ALTER TABLE ...\"]\n"
        "# DOWNGRADE_SQL = [...]\n\n"
        "UPGRADE_SQL = []\n"
        "DOWNGRADE_SQL = []\n" % path.stem
    )
    return path
