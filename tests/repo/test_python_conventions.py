"""Python conventions Ruff has no rule for."""

from __future__ import annotations

import ast
import importlib
import inspect
import pkgutil
from collections.abc import Iterator
from pathlib import Path

REPO: Path = Path(__file__).resolve().parents[2]
# Everything that is NosArch code. External integration code, such as Nautilus extensions, lives under a module's `root/`.
SOURCES: list[Path] = sorted(
    path
    for root in ("nosarch", "scripts")
    for path in (REPO / root).rglob("*.py")
    if "root" not in path.relative_to(REPO).parts
)


def _trees() -> Iterator[tuple[Path, ast.Module]]:
    for path in SOURCES:
        yield path.relative_to(REPO), ast.parse(path.read_text(encoding="utf-8"))


def _is_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:
        return False


def test_functions_are_called_through_their_module() -> None:
    """`import nosarch.a.b` then `nosarch.a.b.f()`, so a call site shows where the name comes from.

    `from` imports are for classes, constants and submodules. A package's `__init__.py` re-exports freely.
    """
    offenders: list[str] = []
    for path, tree in _trees():
        if path.name == "__init__.py":
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom) or not (node.module or "").startswith("nosarch"):
                continue
            assert node.module is not None
            for alias in node.names:
                if _is_module(f"{node.module}.{alias.name}"):
                    continue
                if inspect.isfunction(getattr(importlib.import_module(node.module), alias.name)):
                    offenders.append(f"{path}:{node.lineno}: from {node.module} import {alias.name}")
    assert offenders == []


def test_engine_steps_call_the_command_runner_at_call_time() -> None:
    """Tests replace `nosarch.engine.command.run`. A name bound at import keeps the real one."""
    offenders: list[str] = [
        f"{path}:{node.lineno}"
        for path, tree in _trees()
        if path.parts[:2] == ("nosarch", "engine") and path.name != "__init__.py"
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and node.module == "nosarch.engine.command"
        and {"run", "sh"} & {alias.name for alias in node.names}
    ]
    assert offenders == []


def test_setup_collections_are_extended_not_reassigned() -> None:
    """`|=` or `+=`: an assignment drops what an earlier line added."""
    collections: set[str] = {"users", "modules", "disabled_modules", "steps", "ignored"}
    offenders: list[str] = [
        f"{path}:{node.lineno}: {ast.unparse(target)}"
        for path, tree in _trees()
        if path.parts[:2] == ("nosarch", "definition")
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Attribute) and target.attr in collections and ast.unparse(target.value) != "self"
    ]
    assert offenders == []


def test_every_engine_step_and_kind_is_wired_up() -> None:
    """A declaration decorator whose kind no step diffs never reaches `on_change`."""
    import nosarch.engine.changes
    import nosarch.engine.steps

    diffed: set[str] = {kind for kinds in nosarch.engine.steps.KINDS.values() for kind in kinds}
    assert diffed == set(nosarch.engine.changes.KINDS)
    assert set(nosarch.engine.steps.KINDS) <= set(nosarch.engine.steps.STEPS)
    modules: set[str] = {info.name for info in pkgutil.iter_modules(nosarch.engine.steps.__path__)}
    assert modules == set(nosarch.engine.steps.STEPS)
