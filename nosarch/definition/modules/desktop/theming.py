import os
from typing import override

import nosarch.definition.shared.apply
import nosarch.definition.shared.dotfiles
import nosarch.engine

# Change this import to change the active theme.
from nosarch.definition.modules.desktop.themes.nosarch_blue_dark.nosarch_blue_dark import THEME
from nosarch.definition.user_config import UserConfigReader
from nosarch.engine import Directory, File, Symlink


def get_current_theme() -> dict[str, str]:
    return THEME


def _wallpaper_dir() -> str:
    return os.path.join(os.path.dirname(__file__), "themes", THEME["%FILENAME%"], "wallpapers")


def wallpaper_path(username: str, *, lockscreen: bool = False) -> str:
    # hyprpaper decides the image type from the filename. A link with no extension is not a wallpaper.
    stem: str = "current-lockscreen-wallpaper" if lockscreen else "current-wallpaper"
    extension: str = os.path.splitext(THEME["%DEFAULT_WALLPAPER%"])[1]
    return f"/home/{username}/.local/share/nosarch/current-theme/{stem}{extension}"


class ThemingModule(nosarch.engine.Module):
    def __init__(self, user_config_reader: UserConfigReader) -> None:
        super().__init__(name="theming")
        self._user_config: UserConfigReader = user_config_reader
        self._username: str = self._user_config.user.username

        self._dotfiles: nosarch.definition.shared.dotfiles.Dotfiles = nosarch.definition.shared.dotfiles.Dotfiles(
            nosarch.definition.shared.dotfiles.beside(__file__)
        )

    @override
    def file_variables(self) -> dict[str, str]:
        variables: dict[str, str] = dict(THEME)

        style: str = variables["%THEME_STYLE%"]
        if style not in ("dark", "light"):
            raise ValueError(f"[THEME] Unknown theme style {style!r}; expected 'dark' or 'light'.")

        # GSettings maps the theme's dark/light style to org.gnome.desktop.interface color-scheme.
        # GTK settings.ini alone does not set the portal's color-scheme that apps and websites follow.
        variables["%GSettings_COLOR_SCHEME%"] = "prefer-dark" if style == "dark" else "prefer-light"

        variables["%CURRENT_WALLPAPER%"] = wallpaper_path(self._username)
        variables["%CURRENT_LOCKSCREEN_WALLPAPER%"] = wallpaper_path(self._username, lockscreen=True)

        return variables

    @override
    def files(self) -> dict[str, File]:
        files: dict[str, File] = self._dotfiles.files("/usr/share/glib-2.0/schemas/90-nosarch-theme.gschema.override")

        return files

    @override
    def directories(self) -> dict[str, Directory]:
        return {
            f"/home/{self._username}/.local/share/nosarch/current-theme/wallpapers": Directory(
                source_directory=_wallpaper_dir(), bin_files=True, owner=f"{self._username}"
            )
        }

    @override
    def symlinks(self) -> dict[str, str | Symlink]:
        # To test: Would break if symlinks were made BEFORE the directories were created
        wallpaper: str = (
            f"/home/{self._username}/.local/share/nosarch/current-theme/wallpapers/{THEME['%DEFAULT_WALLPAPER%']}"
        )
        return {
            wallpaper_path(self._username): Symlink(target=wallpaper, owner=f"{self._username}"),
            wallpaper_path(self._username, lockscreen=True): Symlink(target=wallpaper, owner=f"{self._username}"),
        }

    @override
    def on_change(self, changes: nosarch.engine.Changes) -> None:
        if changes.files_changed("/usr/share/glib-2.0/schemas/90-nosarch-theme.gschema.override"):
            nosarch.definition.shared.apply.rebuild_gsettings()
