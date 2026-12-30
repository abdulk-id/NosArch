"""Which parts of NosArch may import which."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

REPO: Path = Path(__file__).resolve().parents[2]
NOSARCH: Path = REPO / "nosarch"
_MODULES: str = "nosarch.definition.modules."


def _imports(folder: Path) -> Iterator[tuple[Path, str]]:
    """Every NosArch name imported under `folder`, leaving out the dotfiles in `dotfiles/`."""
    for path in sorted(folder.rglob("*.py")):
        relative: Path = path.relative_to(REPO)
        if "dotfiles" in relative.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names: list[str] = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [f"{node.module}.{alias.name}" for alias in node.names]
            else:
                continue
            yield from ((relative, name) for name in names if name.startswith("nosarch."))


def test_the_engine_knows_nothing_about_the_definition() -> None:
    assert [
        f"{path}: {name}" for path, name in _imports(NOSARCH / "engine") if not name.startswith("nosarch.engine")
    ] == []


def test_shared_code_imports_no_module() -> None:
    shared: Path = NOSARCH / "definition" / "shared"
    assert [f"{path}: {name}" for path, name in _imports(shared) if name.startswith(_MODULES)] == []


def test_modules_do_not_import_each_other() -> None:
    """What two modules need goes in `definition/shared/`. Only `source.py` knows about all of them."""
    offenders: list[str] = []
    for path, name in _imports(NOSARCH / "definition" / "modules"):
        # nosarch/definition/modules/<module>/...
        own: str = path.parts[3]
        if name.startswith(_MODULES) and name.removeprefix(_MODULES).split(".")[0] != own:
            offenders.append(f"{path}: {name}")
    assert offenders == []
