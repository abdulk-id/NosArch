"""How an app is pointed at NosArch's config while the user's own still wins."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

import nosarch.definition.shared.paths

REPO: Path = Path(__file__).resolve().parents[2]
DOTFILES: Path = REPO / "nosarch" / "definition" / "modules" / "desktop" / "dotfiles"
SCRIPTS: Path = DOTFILES / "usr" / "local" / "bin" / "nosarch"


def _run(script: str, *args: str, home: Path, commands: tuple[str, ...]) -> list[str]:
    """Run a script with `commands` replaced by stubs, and return the command line of the one it ran."""
    bin_dir: Path = home / "bin"
    bin_dir.mkdir(exist_ok=True)
    for command in commands:
        stub: Path = bin_dir / command
        stub.write_text('#!/bin/sh\necho "${0##*/} $*"\n', encoding="utf-8")
        stub.chmod(0o755)

    environment: dict[str, str] = {
        "HOME": str(home),
        "XDG_RUNTIME_DIR": str(home / "run"),
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
    }
    result: subprocess.CompletedProcess[str] = subprocess.run(
        ["sh", str(SCRIPTS / script), *args], check=True, capture_output=True, text=True, env=environment
    )
    return result.stdout.split()


def _write(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(("app", "command"), [("swaync", "swaync"), ("swayosd", "swayosd-server")])
def test_the_users_stylesheet_is_imported_after_nosarchs(app: str, command: str, tmp_path: Path) -> None:
    generated: Path = tmp_path / "run" / "nosarch" / f"{app}.css"
    nosarch_style: str = f'@import "/usr/share/nosarch/layered/{app}/style.css";'

    ran: list[str] = _run("nosarch-layered", app, home=tmp_path, commands=(command,))
    assert ran == [command, "--style", str(generated)]
    assert generated.read_text().splitlines() == [nosarch_style]

    user_style: Path = _write(tmp_path / ".config" / app / "style.css")
    _run("nosarch-layered", app, home=tmp_path, commands=(command,))
    assert generated.read_text().splitlines() == [nosarch_style, f'@import "{user_style}";']


def test_waybar_includes_the_users_config_before_nosarchs(tmp_path: Path) -> None:
    """Between includes waybar keeps the first value of a key."""
    generated: Path = tmp_path / "run" / "nosarch" / "waybar.jsonc"
    system: str = "/usr/share/nosarch/layered/waybar/config.jsonc"

    ran: list[str] = _run("nosarch-layered", "waybar", home=tmp_path, commands=("waybar",))
    assert ran == ["waybar", "--config", str(generated), "--style", str(generated.with_suffix(".css"))]
    assert generated.read_text() == f'{{ "include": ["{system}"] }}\n'

    user_config: Path = _write(tmp_path / ".config" / "waybar" / "config.jsonc")
    _run("nosarch-layered", "waybar", home=tmp_path, commands=("waybar",))
    assert generated.read_text() == f'{{ "include": ["{user_config}", "{system}"] }}\n'


def test_the_share_picker_gets_nosarchs_config_only_without_one_of_the_users(tmp_path: Path) -> None:
    picker: str = "hyprland-preview-share-picker"
    system: str = f"{nosarch.definition.shared.paths.CONFIG_DIR}/{picker}/config.yaml"

    assert _run("nosarch-share-picker", "--allow-token", home=tmp_path, commands=(picker,)) == [
        picker,
        "--config",
        system,
        "--allow-token",
    ]

    _write(tmp_path / ".config" / picker / "config.yaml")
    assert _run("nosarch-share-picker", "--allow-token", home=tmp_path, commands=(picker,)) == [picker, "--allow-token"]


@pytest.mark.parametrize("inherited", [None, "/etc/xdg", "/usr/share/nosarch/xdg:/etc/xdg"])
def test_a_login_shell_puts_nosarchs_config_first_once(inherited: str | None) -> None:
    environment: dict[str, str] = {"PATH": os.environ["PATH"]}
    if inherited:
        environment["XDG_CONFIG_DIRS"] = inherited

    result: subprocess.CompletedProcess[str] = subprocess.run(
        [
            "sh",
            "-eu",
            "-c",
            '. "$1"; echo "$XDG_CONFIG_DIRS"; echo "$HYPRLAND_CONFIG"',
            "sh",
            str(DOTFILES / "etc" / "profile.d" / "nosarch-xdg.sh"),
        ],
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )

    assert result.stdout.split() == [
        f"{nosarch.definition.shared.paths.CONFIG_DIR}:/etc/xdg",
        f"{nosarch.definition.shared.paths.HYPR_DIR}/hyprland.lua",
    ]
