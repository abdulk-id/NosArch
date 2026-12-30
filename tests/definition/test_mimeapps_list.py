"""The default applications written to mimeapps.list."""

import re

import pytest

from nosarch.definition.modules.desktop import mimeapps_list
from nosarch.definition.user_config import DevSetup


def _entries(content: str) -> dict[str, str]:
    lines: list[str] = content.splitlines()
    assert lines[0] == "[Default Applications]"
    entries: dict[str, str] = {}
    for line in lines[1:]:
        # Every line is `mime/type=desktop-file`: no blank or whitespace-only line, no second `=`.
        assert re.fullmatch(r"[a-z0-9.+-]+/[A-Za-z0-9.+_-]+=[^=;\s]+\.desktop", line), repr(line)
        mime, app = line.split("=")
        entries[mime] = app
    return entries


def test_no_dev_setup_has_no_editor_defaults() -> None:
    entries: dict[str, str] = _entries(mimeapps_list.render_mimeapps(DevSetup(enabled=False, editors=["zed"])))
    assert "application/json" not in entries


def test_zed_is_the_default_when_configured() -> None:
    entries: dict[str, str] = _entries(mimeapps_list.render_mimeapps(DevSetup(enabled=True, editors=["zed"])))
    assert entries["application/json"] == "dev.zed.Zed.desktop"
    assert entries["application/x-desktop"] == "dev.zed.Zed.desktop"
    assert set(mimeapps_list.dev_mime_types) <= set(entries)


def test_neovim_is_the_default_without_zed() -> None:
    entries: dict[str, str] = _entries(mimeapps_list.render_mimeapps(DevSetup(enabled=True, editors=["neovim"])))
    assert set(entries[mime] for mime in mimeapps_list.dev_mime_types) == {"nvim.desktop"}


@pytest.mark.parametrize("editors", [[], ["jetbrains"], ["vscode", "codium"]])
def test_editors_without_a_desktop_file_leave_the_default(editors: list[str]) -> None:
    entries: dict[str, str] = _entries(mimeapps_list.render_mimeapps(DevSetup(enabled=True, editors=editors)))
    assert "application/json" not in entries
    assert not any(app == "dev.zed.Zed.desktop" for app in entries.values())


def test_no_entry_points_at_a_removed_app() -> None:
    entries: dict[str, str] = _entries(mimeapps_list.render_mimeapps(DevSetup(enabled=True, editors=["zed"])))
    assert "zen.desktop" not in entries.values()
    assert "github-handler.desktop" not in entries.values()

    # The browser is left to the browser's own default setting.
    assert not any(mime.startswith("x-scheme-handler/http") for mime in entries)
