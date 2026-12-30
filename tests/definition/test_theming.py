"""The wallpaper a theme starts with."""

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
