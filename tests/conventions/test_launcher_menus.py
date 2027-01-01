"""The launcher's search runs the Lua menus on every keystroke, so they must stay quick."""

from __future__ import annotations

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
