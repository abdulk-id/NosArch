"""Hyprland accepts the configs as they are deployed, with every setup switched on.

Only what runs while a config loads is checked, not the code inside `hl.on(...)`. Skipped where Hyprland is not
installed, such as CI.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from subprocess import CompletedProcess

import pytest

import nosarch.engine

pytestmark = pytest.mark.skipif(shutil.which("Hyprland") is None, reason="needs Hyprland")

# The `build` fixture forbids subprocesses, and checking a config needs one.
_REAL_RUN = subprocess.run
_REAL_POPEN = subprocess.Popen


def _verify(config: Path, home: Path) -> CompletedProcess[str]:
    with pytest.MonkeyPatch.context() as real:
        real.setattr(subprocess, "Popen", _REAL_POPEN)
        # A bare environment, so a running compositor is never involved.
        return _REAL_RUN(
            ["Hyprland", "--verify-config", "--config", str(config)],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env={"HOME": str(home), "XDG_RUNTIME_DIR": str(home), "PATH": "/usr/bin"},
        )


def _deploy(setup: nosarch.engine.Setup, root: Path) -> None:
    """Render every declared Hyprland file under `root`, as the files step would under `/`."""
    for module in setup.modules:
        variables: dict[str, str] = module.file_variables()
        for target, file in module.files().items():
            if "/hypr/" not in target and not target.endswith("/hyprland.lua"):
                continue
            path: Path = root / target.lstrip("/")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(file.render(variables))


@pytest.mark.parametrize("config", ["home/alice/.config/hypr/hyprland.lua", "usr/share/sddm/hyprland.lua"])
def test_hyprland_accepts_the_config(config: str, build: Callable[..., nosarch.engine.Setup], tmp_path: Path) -> None:
    _deploy(build(), tmp_path)

    result: CompletedProcess[str] = _verify(tmp_path / config, tmp_path / "home" / "alice")

    assert result.returncode == 0, result.stdout + result.stderr


def test_a_mistake_fails_the_check(tmp_path: Path) -> None:
    """The test above means nothing if a Hyprland update makes `--verify-config` exit 0 regardless."""
    config: Path = tmp_path / "hyprland.lua"
    config.write_text("hl.config({ general = { no_such_option = 1 } })\n", encoding="utf-8")

    assert _verify(config, tmp_path).returncode != 0
