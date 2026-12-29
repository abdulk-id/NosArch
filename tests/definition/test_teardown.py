"""Switching a packaging method off: what is offered for deletion, and the second copies of that knowledge."""

from __future__ import annotations

import pkgutil
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

import nosarch.definition.modules.packaging
import nosarch.definition.modules.packaging.flatpak
import nosarch.engine
import nosarch.engine.output
import nosarch.engine.steps.snap

REPO: Path = Path(__file__).resolve().parents[2]
SYSTEM_ROOT: Path = REPO / "nosarch" / "dotfiles" / "system-root"
LIBRARIES: Path = SYSTEM_ROOT / "usr" / "local" / "bin" / "util" / "package"
METHODS: list[str] = sorted(info.name for info in pkgutil.iter_modules(nosarch.definition.modules.packaging.__path__))

Build = Callable[..., nosarch.engine.Setup]
# The `build` fixture forbids subprocesses, and these tests read the shell scripts with one.
_REAL_RUN = subprocess.run
_REAL_POPEN = subprocess.Popen


def _sh(script: str) -> str:
    with pytest.MonkeyPatch.context() as real:
        real.setattr(subprocess, "Popen", _REAL_POPEN)
        return _REAL_RUN(
            ["sh", "-c", script],
            check=True,
            capture_output=True,
            text=True,
            env={"SUDO_USER": "alice", "PATH": "/usr/bin"},
        ).stdout


@pytest.mark.parametrize("method", METHODS)
def test_cleanup_offers_what_on_disable_offers(method: str, build: Build, monkeypatch: pytest.MonkeyPatch) -> None:
    """Declining `on_disable` leaves the data, and `nosarch-package cleanup` is the only way back to the offer.

    Each packaging module needs a `_<method>_leftovers` in cleanup.sh listing the same paths.
    """
    listed: str = _sh(f'. "{LIBRARIES}/cleanup.sh"; _{method}_leftovers')

    setup: nosarch.engine.Setup = build(enabled=False)
    module: nosarch.engine.Module = next(module for module in setup.disabled_modules if module.name == method)
    offered: list[str] = []
    monkeypatch.setattr(Path, "exists", lambda self, **kwargs: True)
    monkeypatch.setattr(nosarch.engine.output, "prompt_confirm", lambda message, default: False)
    monkeypatch.setattr(
        nosarch.engine.output,
        "print_list",
        lambda message, items, one_per_line=False: offered.extend(items) if "can be deleted" in message else None,
    )
    module.on_disable()

    assert sorted(offered) == sorted(listed.split())


@pytest.mark.parametrize("method", METHODS)
def test_on_disable_asks_with_no_as_the_default(method: str, build: Build, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a terminal a prompt takes its default, so anything that deletes user data defaults to no."""
    setup: nosarch.engine.Setup = build(enabled=False)
    module: nosarch.engine.Module = next(module for module in setup.disabled_modules if module.name == method)
    defaults: list[bool] = []
    monkeypatch.setattr(Path, "exists", lambda self, **kwargs: True)
    monkeypatch.setattr(
        nosarch.engine.output, "prompt_confirm", lambda message, default: bool(defaults.append(default))
    )
    module.on_disable()
    assert defaults == [False]


@pytest.mark.parametrize(
    "name", ["bare", "snapd", "core", "core18", "core20", "core22", "core24", "kernel-common", "firefox", "hello"]
)
def test_both_snap_removal_paths_keep_the_same_base_snaps(name: str) -> None:
    """Removing a base snap breaks every other snap. The engine step and `nosarch-package` each decide separately."""
    shell: str = _sh(f'. "{LIBRARIES}/snap.sh"; if snap_is_base {name} ""; then echo base; else echo not; fi')
    step = nosarch.engine.steps.snap
    engine_keeps: bool = name in step._BASE_SNAP_NAMES or name.startswith(step._BASE_SNAP_PREFIXES)
    assert engine_keeps == (shell.strip() == "base")


def test_flathub_hook_runs_the_same_command_as_before_update(build: Build, monkeypatch: pytest.MonkeyPatch) -> None:
    """The hook covers the run that installs flatpak, `before_update` every later one."""
    hook: str = (SYSTEM_ROOT / "etc" / "pacman.d" / "hooks" / "10-flatpak-flathub.hook").read_text()
    exec_line: str = next(line for line in hook.splitlines() if line.startswith("Exec = "))
    ran: list[list[str]] = []
    monkeypatch.setattr(nosarch.definition.modules.packaging.flatpak.shutil, "which", lambda name: "/usr/bin/flatpak")
    monkeypatch.setattr(nosarch.engine, "run", lambda cmd, **kwargs: ran.append(cmd) or "")

    nosarch.definition.modules.packaging.flatpak.FlatpakModule("alice").before_update()

    assert exec_line.removeprefix("Exec = /usr/bin/").split() == ran[0]


@pytest.mark.parametrize("method", METHODS)
def test_declining_on_disable_runs_nothing(method: str, build: Build, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ask first. Anything run before the question happens even when the answer is no."""
    setup: nosarch.engine.Setup = build(enabled=False)
    module: nosarch.engine.Module = next(module for module in setup.disabled_modules if module.name == method)
    ran: list[list[str]] = []
    monkeypatch.setattr(Path, "exists", lambda self, **kwargs: True)
    monkeypatch.setattr(shutil, "which", lambda name, **kwargs: f"/usr/bin/{name}")
    monkeypatch.setattr(nosarch.engine.output, "prompt_confirm", lambda message, default: False)
    monkeypatch.setattr(nosarch.engine, "run", lambda cmd, **kwargs: ran.append(cmd) or "")
    monkeypatch.setattr(nosarch.engine, "sh", lambda script, **kwargs: ran.append([script]) or "")
    module.on_disable()
    assert ran == []


def test_flatpak_does_not_ask_a_second_time(build: Build, monkeypatch: pytest.MonkeyPatch) -> None:
    """A "no" to Flatpak's own prompt would leave the apps, and the directories would be deleted from under them."""
    setup: nosarch.engine.Setup = build(enabled=False)
    module: nosarch.engine.Module = next(module for module in setup.disabled_modules if module.name == "flatpak")
    ran: list[list[str]] = []
    monkeypatch.setattr(Path, "exists", lambda self, **kwargs: True)
    # The paths are real ones, so nothing may be deleted on a machine that has them.
    monkeypatch.setattr(Path, "unlink", lambda self, **kwargs: None)
    monkeypatch.setattr(shutil, "rmtree", lambda *args, **kwargs: None)
    monkeypatch.setattr(shutil, "which", lambda name, **kwargs: f"/usr/bin/{name}")
    monkeypatch.setattr(nosarch.engine.output, "prompt_confirm", lambda message, default: True)
    monkeypatch.setattr(nosarch.engine, "run", lambda cmd, **kwargs: ran.append(cmd) or "")

    module.on_disable()

    assert [command[1] for command in ran] == ["uninstall", "uninstall"]
    assert all("--assumeyes" in command for command in ran)
