from nosarch.definition.user_config import DevSetup, UserConfigReader

# No browser is listed. A browser's own "make default" setting writes ~/.config/mimeapps.list, which is read before
# this file, and until one does, xdg and gio pick an installed browser. A hidden routing entry here would not
# help: xdg treats a Hidden=true entry as deleted, while gio still hands links to it.
desktop_mimes: dict[str, str] = {
    "inode/directory": "org.gnome.Nautilus.desktop",
    # Images
    "image/png": "org.gnome.Loupe.desktop",
    "image/jpeg": "org.gnome.Loupe.desktop",
    "image/gif": "org.gnome.Loupe.desktop",
    "image/webp": "org.gnome.Loupe.desktop",
    "image/bmp": "org.gnome.Loupe.desktop",
    "image/tiff": "org.gnome.Loupe.desktop",
    "image/svg+xml": "org.gnome.Loupe.desktop",
    # PDF
    "application/pdf": "org.gnome.Papers.desktop",
    # Video
    "video/mp4": "io.github.celluloid_player.Celluloid.desktop",
    "video/x-msvideo": "io.github.celluloid_player.Celluloid.desktop",
    "video/x-matroska": "io.github.celluloid_player.Celluloid.desktop",
    "video/x-flv": "io.github.celluloid_player.Celluloid.desktop",
    "video/x-ms-wmv": "io.github.celluloid_player.Celluloid.desktop",
    "video/mpeg": "io.github.celluloid_player.Celluloid.desktop",
    "video/ogg": "io.github.celluloid_player.Celluloid.desktop",
    "video/webm": "io.github.celluloid_player.Celluloid.desktop",
    "video/quicktime": "io.github.celluloid_player.Celluloid.desktop",
    "video/3gpp": "io.github.celluloid_player.Celluloid.desktop",
    "video/3gpp2": "io.github.celluloid_player.Celluloid.desktop",
    "video/x-ms-asf": "io.github.celluloid_player.Celluloid.desktop",
    "video/x-ogm+ogg": "io.github.celluloid_player.Celluloid.desktop",
    "video/x-theora+ogg": "io.github.celluloid_player.Celluloid.desktop",
    "application/ogg": "io.github.celluloid_player.Celluloid.desktop",
    # Text
    "text/plain": "org.gnome.TextEditor.desktop",
    "text/english": "org.gnome.TextEditor.desktop",
    # AppImages
    "application/x-appimage": "nosarch-appimage-installer.desktop",
    "application/x-iso9660-appimage": "nosarch-appimage-installer.desktop",
}

# The desktop file of each editor that is a sensible default for code. Editors missing here, such as the JetBrains
# IDEs and the VS Code builds, are left to the text editor default.
_EDITOR_DESKTOP_FILES: dict[str, str] = {"neovim": "nvim.desktop", "zed": "dev.zed.Zed.desktop"}

dev_mime_types: tuple[str, ...] = (
    # Code files
    "application/json",
    "application/xml",
    "application/x-desktop",
    "application/x-shellscript",
    "text/css",
    "text/x-makefile",
    "text/x-c",
    "text/x-c++",
    "text/x-c++hdr",
    "text/x-c++src",
    "text/x-chdr",
    "text/x-csrc",
    "text/x-java",
    "text/x-moc",
    "text/x-pascal",
    "text/x-tcl",
    "text/x-tex",
    "text/xml",
    "text/x-shellscript",
)


def _dev_editor_desktop_file(editors: list[str]) -> str | None:
    """The desktop file of the first configured editor that has one."""
    for editor in editors:
        if editor in _EDITOR_DESKTOP_FILES:
            return _EDITOR_DESKTOP_FILES[editor]
    return None


def get_mimeapps_content() -> str:
    return render_mimeapps(UserConfigReader.load().setups.dev)


def render_mimeapps(dev: DevSetup) -> str:
    lines: list[str] = ["[Default Applications]"]

    for mime, app in desktop_mimes.items():
        lines.append(f"{mime}={app}")

    editor: str | None = _dev_editor_desktop_file(dev.editors) if dev.enabled else None
    if editor is not None:
        for mime in dev_mime_types:
            lines.append(f"{mime}={editor}")

    return "\n".join(lines) + "\n"
