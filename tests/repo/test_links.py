"""Relative links in the Markdown files point at files that exist."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO: Path = Path(__file__).resolve().parents[2]
PAGES: list[Path] = sorted([*REPO.glob("*.md"), *(REPO / "docs").rglob("*.md"), REPO / ".drafts" / "optional-luks.md"])
_LINK: re.Pattern[str] = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


@pytest.mark.parametrize("page", PAGES, ids=lambda page: str(page.relative_to(REPO)))
def test_relative_links_resolve(page: Path) -> None:
    targets: list[str] = [target for target in _LINK.findall(page.read_text(encoding="utf-8")) if "://" not in target]
    assert [target for target in targets if not (page.parent / target).exists()] == []
