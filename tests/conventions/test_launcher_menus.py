"""The launcher's search runs the Lua menus on every keystroke, so they must stay quick."""

from __future__ import annotations

import re
from pathlib import Path

MODULES: Path = Path(__file__).resolve().parents[2] / "nosarch" / "definition" / "modules"


def test_no_menu_reads_from_powerprofilesctl() -> None:
    """`powerprofilesctl` starts a Python interpreter. Running it from an action is fine, listing with it is not."""
    menus: list[Path] = list(MODULES.glob("*/dotfiles/**/elephant/menus/*.lua"))

    assert menus
    assert [menu.name for menu in menus if 'io.popen("powerprofilesctl' in menu.read_text(encoding="utf-8")] == []


def test_menu_names_are_capitalised() -> None:
    """Search results show a menu's `NamePretty` under each of its items."""
    for menu in MODULES.glob("*/dotfiles/**/elephant/menus/*.lua"):
        name: str = menu.read_text(encoding="utf-8").split('NamePretty = "', 1)[1]

        assert name[0].isupper(), menu.name


def test_menu_icons_are_not_part_of_the_label() -> None:
    """A glyph goes in `Icon`, which Walker draws in its own column, so labels and menu names line up."""
    for menu in MODULES.glob("*/dotfiles/**/elephant/menus/*.lua"):
        labels: list[str] = re.findall(r'Text = "([^"]*)"', menu.read_text(encoding="utf-8"))

        assert all(label[:1].isascii() for label in labels), menu.name


def test_every_menu_gets_the_launcher_row() -> None:
    """A menu missing from the module's list falls back to Walker's own row, without an icon tile."""
    module: str = (MODULES / "desktop" / "module.py").read_text(encoding="utf-8")
    listed: str = module.split("_LAUNCHER_MENUS: tuple[str, ...] = (", 1)[1].split(")", 1)[0]

    names: list[str] = [
        menu.read_text(encoding="utf-8").split('\nName = "', 1)[1].split('"', 1)[0]
        for menu in MODULES.glob("*/dotfiles/**/elephant/menus/*.lua")
    ]

    assert sorted(re.findall(r'"([^"]+)"', listed)) == sorted(names)
