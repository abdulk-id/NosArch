"""`on_change` records what to apply, and `ApplyModule` runs it later in a fixed order."""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterator

import pytest

import nosarch.definition.shared.apply
import nosarch.definition.shared.graphical_session
import nosarch.engine
import nosarch.engine.changes

Build = Callable[..., nosarch.engine.Setup]

# What applies a change to the running system. A hook that runs one of these itself runs it once per module, out of
# order, and `reboot` or a logout ends the run.
_APPLY_PROGRAMS: frozenset[str] = frozenset(
    {
        "glib-compile-schemas",
        "hyprctl",
        "limine-mkinitcpio",
        "loginctl",
        "mkinitcpio",
        "pkill",
        "reboot",
        "shutdown",
        "swaync-client",
        "sysctl",
        "systemctl",
        "systemd-tmpfiles",
        "udevadm",
    }
)

_REQUESTS: dict[str, Callable[..., None]] = {
    name: function
    for name, function in inspect.getmembers(nosarch.definition.shared.apply, inspect.isfunction)
    if function.__module__ == nosarch.definition.shared.apply.__name__
    and not name.startswith("_")
    and name not in ("flush", "request_logout", "request_reboot")
}


@pytest.fixture(autouse=True)
def clean_queue() -> Iterator[None]:
    nosarch.definition.shared.apply._clear()
    yield
    nosarch.definition.shared.apply._clear()


@pytest.fixture
def commands(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Every command the apply step or a hook runs, in order. A graphical session is present."""
    ran: list[list[str]] = []

    def record(cmd: list[str], **kwargs: object) -> str:
        ran.append(cmd)
        return ""

    def record_in_session(cmd: list[str]) -> bool:
        ran.append(cmd)
        return True

    monkeypatch.setattr(nosarch.engine, "run", record)
    monkeypatch.setattr(nosarch.engine, "sh", lambda script, **kwargs: record(["/bin/sh", "-c", script]))
    monkeypatch.setattr(nosarch.definition.shared.graphical_session, "has_graphical_session", lambda: True)
    monkeypatch.setattr(nosarch.definition.shared.graphical_session, "run_in_session", record_in_session)
    return ran


def _call(function: Callable[..., None]) -> None:
    function(*("alice" for _ in inspect.signature(function).parameters))


@pytest.mark.parametrize("name", sorted(_REQUESTS))
def test_every_request_runs_something(name: str, commands: list[list[str]]) -> None:
    """A request whose name is missing from `_ROOT_ORDER` and `_SESSION` is recorded and then silently dropped."""
    _call(_REQUESTS[name])
    nosarch.definition.shared.apply.flush()
    assert commands, f"apply.{name}() records a request that flush() never runs"


def test_order_of_a_run_that_requests_everything(commands: list[list[str]]) -> None:
    for function in _REQUESTS.values():
        _call(function)
        _call(function)
    nosarch.definition.shared.apply.flush()

    lines: list[str] = [" ".join(command) for command in commands]
    reload: int = lines.index("systemctl daemon-reload")
    assert all(reload < index for index, line in enumerate(lines) if "restart" in line and "systemctl" in line)
    assert lines.index("systemctl --user -M alice@ daemon-reload") < next(
        index for index, line in enumerate(lines) if "try-restart" in line
    )
    assert lines[-1] == "limine-mkinitcpio", "the slow initramfs build runs last, once"
    assert len(lines) == len(set(lines)), "a request made twice runs once"


def test_a_failing_command_does_not_stop_the_rest(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[list[str]] = []

    def fail(cmd: list[str], **kwargs: object) -> str:
        ran.append(cmd)
        raise OSError("boom")

    monkeypatch.setattr(nosarch.engine, "run", fail)
    nosarch.definition.shared.apply.reload_systemd()
    nosarch.definition.shared.apply.apply_sysctl()
    nosarch.definition.shared.apply.flush()
    assert len(ran) == 2


class _Everything(nosarch.engine.Changes):
    """Answers yes to every question."""

    def files_changed(self, *paths: str) -> bool:
        return True

    def files_changed_in_dirs(self, *target_dirs: str) -> bool:
        return True

    def package_changed(self, *names: str, kinds: tuple[str, ...] | None = None) -> bool:
        return True


def test_on_change_only_requests(build: Build, commands: list[list[str]], monkeypatch: pytest.MonkeyPatch) -> None:
    """`on_change` queues what has to be applied. `ApplyModule` runs the queue once, after every hook."""
    setup: nosarch.engine.Setup = build()
    # `dev_setup` installs the user's tools from its hook. That is work, not applying a change to a session.
    monkeypatch.setattr("nosarch.definition.modules.dev_setup.module.DevSetupModule._bootstrap_lazyvim", lambda _: None)
    for module in setup.modules:
        module.on_change(_Everything())
    assert [command for command in commands if command[0] in _APPLY_PROGRAMS] == []
