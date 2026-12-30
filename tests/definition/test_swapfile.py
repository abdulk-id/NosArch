"""The kernel parameters for hibernating to the swapfile."""

from collections.abc import Callable

import pytest

import nosarch.definition.modules.system.swapfile
import nosarch.engine


@pytest.mark.parametrize("dry_run", [True, False])
def test_a_dry_run_does_not_read_the_swapfile_offset(
    dry_run: bool, build: Callable[..., nosarch.engine.Setup], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The file is readable by root only."""
    system: nosarch.engine.Module = next(module for module in build().modules if module.name == "system")
    monkeypatch.setattr(nosarch.definition.modules.system.swapfile, "get_resume_offset", lambda: "1234")
    system.dry_run = dry_run

    assert system.file_variables()["%RESUME_PARAMS%"].endswith("=<read at apply time>" if dry_run else "=1234")
