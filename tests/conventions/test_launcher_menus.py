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


def test_esc_leads_back_to_the_menu_that_opened_this_one() -> None:
    """Walker goes to a menu's `Parent` on Esc. The main menu has none, so Esc closes the launcher there."""
    menus: dict[str, str] = {}
    for menu in MODULES.glob("*/dotfiles/**/elephant/menus/*.lua"):
        source: str = menu.read_text(encoding="utf-8")
        menus[source.split('\nName = "', 1)[1].split('"', 1)[0]] = source

    for name, source in menus.items():
        for opened in re.findall(r'SubMenu = "([\w-]+)"', source):
            # `home` stands in for `main`, see home.lua.
            parent: str = "home" if name == "main" else name
            assert f'\nParent = "{parent}"\n' in menus[opened], opened

    assert "\nParent = " not in menus["main"]


def test_submenus_open_in_the_same_window() -> None:
    """`walker -m` from an entry closes the launcher and opens it again. `SubMenu` switches it in place."""
    for menu in MODULES.glob("*/dotfiles/**/elephant/menus/*.lua"):
        assert "walker -m menus:" not in menu.read_text(encoding="utf-8"), menu.name
