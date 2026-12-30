"""The tasks in `mise.toml` are the only place a development command is spelled out."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO: Path = Path(__file__).resolve().parents[2]
CALLERS: list[Path] = sorted([*(REPO / ".github" / "workflows").glob("*.yml"), REPO / ".pre-commit-config.yaml"])
# A tool that a task wraps, or one of the repository's scripts, at the start of a command.
_DIRECT: re.Pattern[str] = re.compile(
    r"(?:^|run:|entry:|&&|\|\||;)\s*(?:ruff|pytest|shellcheck|makepkg|pre-commit|python3?)\s|scripts/\w+\.py"
)


@pytest.mark.parametrize("path", CALLERS, ids=lambda path: path.name)
def test_commands_run_through_mise(path: Path) -> None:
    lines: list[str] = path.read_text(encoding="utf-8").splitlines()
    assert [line.strip() for line in lines if not line.lstrip().startswith("#") and _DIRECT.search(line)] == []
