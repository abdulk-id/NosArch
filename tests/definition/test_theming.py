"""The wallpaper and dark/light appearance a theme starts with."""

from collections.abc import Callable
from pathlib import Path

import nosarch.engine


def test_the_wallpaper_links_point_at_a_shipped_wallpaper(build: Callable[..., nosarch.engine.Setup]) -> None:
    """A link to a name the theme does not ship is created all the same, and leaves the desktop blank."""
    theming: nosarch.engine.Module = next(module for module in build().modules if module.name == "theming")
    shipped: set[str] = {
        target
        for directory_target, directory in theming.directories().items()
        for target in directory.files(directory_target)
        if Path(target).suffix
    }
    links: list[str | nosarch.engine.Symlink] = list(theming.symlinks().values())

    assert links
    for link in links:
        assert isinstance(link, nosarch.engine.Symlink)
        assert link.target in shipped


def test_the_system_color_scheme_matches_the_theme_style(build: Callable[..., nosarch.engine.Setup]) -> None:
    """Apps that follow the system theme read GSettings, not gtk-*/settings.ini."""

    theming: nosarch.engine.Module = next(module for module in build().modules if module.name == "theming")
    override: str = "/usr/share/glib-2.0/schemas/90-nosarch-theme.gschema.override"
    variables: dict[str, str] = theming.file_variables()
    content: str = theming.files()[override].render(variables).decode()

    expected: str = "prefer-dark" if variables["%THEME_STYLE%"] == "dark" else "prefer-light"
    assert f"color-scheme='{expected}'" in content
