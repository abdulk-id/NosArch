"""The development setup's hooks and the editor it points `EDITOR` at."""

import shutil
from pathlib import Path
from typing import Any

import pytest

import nosarch.definition.shared.apply
import nosarch.engine
from nosarch.definition.modules.dev_setup import module as dev_setup
from nosarch.definition.user_config import DevSetup, Setups, User, UserConfigReader

_HOME: str = "/home/alice"


def _module(editors: list[str]) -> dev_setup.DevSetupModule:
    config: UserConfigReader = UserConfigReader(
        user=User(username="alice"), setups=Setups(dev=DevSetup(enabled=True, editors=editors))
    )
    return dev_setup.DevSetupModule(config)


@pytest.fixture
def commands(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []

    def record(cmd: list[str], **kwargs: Any) -> str:
        calls.append(cmd)
        return ""

    monkeypatch.setattr(nosarch.engine, "run", record)
    monkeypatch.setattr(nosarch.definition.shared.apply, "reload_hyprland", lambda: None)
    monkeypatch.setattr(nosarch.definition.shared.apply, "request_logout", lambda reason: None)
    return calls


@pytest.mark.parametrize(
    ("editors", "expected"),
    [
        (["zed"], "zeditor"),
        (["neovim"], "nvim"),
        (["vscode"], "code"),
        (["code-oss"], "code"),
        (["codium"], "codium"),
        # The first editor with a command wins. JetBrains IDEs have none.
        (["jetbrains", "neovim", "zed"], "nvim"),
        (["zed", "neovim"], "zeditor"),
        (["jetbrains"], "nano"),
        ([], "nano"),
    ],
)
def test_default_editor(editors: list[str], expected: str) -> None:
    assert dev_setup.default_editor(editors) == expected
    assert _module(editors).file_variables()["%EDITOR%"] == expected


def test_editor_is_not_hardcoded() -> None:
    dev_conf: Path = Path("nosarch/definition/modules/dev_setup/dotfiles/usr/lib/environment.d/30-nosarch-dev.conf")
    text: str = dev_conf.read_text()
    assert "zeditor" not in text
    assert "EDITOR=%EDITOR%" in text
    assert "VISUAL=%EDITOR%" in text


def test_mise_is_left_alone_for_an_unrelated_change(commands: list[list[str]]) -> None:
    changes: nosarch.engine.Changes = nosarch.engine.Changes()
    changes.changed_files = {
        "/usr/share/nosarch/xdg/hypr/app-windows/jetbrains.lua",
        f"{_HOME}/.config/zed/settings.json",
    }

    _module(["zed"]).on_change(changes)

    assert commands == []


def test_mise_installs_when_its_config_changes(commands: list[list[str]]) -> None:
    changes: nosarch.engine.Changes = nosarch.engine.Changes()
    changes.changed_files = {"/etc/mise/conf.d/nosarch.toml"}

    _module(["zed"]).on_change(changes)

    assert commands == [["mise", "install"], ["mise", "prune"]]


def test_mise_installs_when_it_arrives(commands: list[list[str]]) -> None:
    changes: nosarch.engine.Changes = nosarch.engine.Changes()
    changes.added_pkgs["pacman"] = {"mise"}

    _module(["zed"]).on_change(changes)

    assert commands == [["mise", "install"], ["mise", "prune"]]


def test_mise_data_is_deleted_after_confirming(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, commands: list[list[str]]
) -> None:
    module: dev_setup.DevSetupModule = _module([])
    userhome: Path = tmp_path / "home"
    data_dir: Path = userhome / "Language-Tooling" / "mise"
    others: list[Path] = [userhome / ".local/share/mise", userhome / ".local/state/mise", userhome / ".cache/mise"]
    for directory in [data_dir, *others]:
        (directory / "installs").mkdir(parents=True)
    unrelated: Path = userhome / "Language-Tooling" / "Gradle"
    unrelated.mkdir()

    monkeypatch.setattr(module, "_userhome", lambda: userhome)
    monkeypatch.setattr(module, "_mise_data_dir", lambda: str(data_dir))
    monkeypatch.setattr(dev_setup.nosarch.engine.output, "prompt_confirm", lambda message, default: True)

    module.on_disable()

    assert not any(path.exists() for path in [data_dir, *others])
    assert unrelated.exists()
    # Nothing runs `mise implode`, which would also try to delete what pacman owns.
    assert commands == []


def test_mise_data_stays_when_declined(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    module: dev_setup.DevSetupModule = _module([])
    data_dir: Path = tmp_path / "mise"
    data_dir.mkdir()
    monkeypatch.setattr(module, "_userhome", lambda: tmp_path)
    monkeypatch.setattr(module, "_mise_data_dir", lambda: str(data_dir))
    monkeypatch.setattr(dev_setup.nosarch.engine.output, "prompt_confirm", lambda message, default: False)

    module.on_disable()

    assert data_dir.exists()


def _clone_starter(monkeypatch: pytest.MonkeyPatch, commands: list[list[str]], nvim_config: Path) -> None:
    def clone(cmd: list[str], **kwargs: Any) -> str:
        commands.append(cmd)
        if cmd[0] == "git":
            (nvim_config / ".git").mkdir(parents=True)
        elif cmd[0] == "rm":
            shutil.rmtree(nvim_config / ".git")
        return ""

    monkeypatch.setattr(nosarch.engine, "run", clone)


def test_lazyvim_starter_is_cloned_once_for_neovim(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, commands: list[list[str]]
) -> None:
    module: dev_setup.DevSetupModule = _module(["neovim"])
    monkeypatch.setattr(module, "_userhome", lambda: tmp_path)
    nvim_config: Path = tmp_path / ".config" / "nvim"
    changes: nosarch.engine.Changes = nosarch.engine.Changes()
    changes.added_pkgs["pacman"] = {"neovim"}
    _clone_starter(monkeypatch, commands, nvim_config)

    module.on_change(changes)
    assert commands == [
        ["git", "clone", "--depth", "1", "https://github.com/LazyVim/starter", str(nvim_config)],
        ["rm", "-rf", str(nvim_config / ".git")],
    ]
    assert not (nvim_config / ".git").exists()

    commands.clear()
    module.on_change(changes)
    assert commands == []


def test_existing_nvim_config_is_left_alone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, commands: list[list[str]]
) -> None:
    module: dev_setup.DevSetupModule = _module(["neovim"])
    monkeypatch.setattr(module, "_userhome", lambda: tmp_path)
    (tmp_path / ".config" / "nvim").mkdir(parents=True)
    changes: nosarch.engine.Changes = nosarch.engine.Changes()
    changes.added_pkgs["pacman"] = {"neovim"}

    module.on_change(changes)

    assert commands == []


def test_lazyvim_starter_is_not_cloned_without_neovim(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, commands: list[list[str]]
) -> None:
    module: dev_setup.DevSetupModule = _module(["zed"])
    monkeypatch.setattr(module, "_userhome", lambda: tmp_path)
    changes: nosarch.engine.Changes = nosarch.engine.Changes()
    changes.added_pkgs["pacman"] = {"neovim"}

    module.on_change(changes)

    assert commands == []
