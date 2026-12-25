"""The Homebrew step: the order of its brew commands, and that brew does not stop to ask."""

from __future__ import annotations

import os
import pwd
from pathlib import Path

import harness
import pytest

import nosarch.engine.command
import nosarch.engine.setup
import nosarch.engine.state
from nosarch.engine.steps import homebrew


def _run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, installed: dict[str, set[str]]) -> None:
    brew: Path = tmp_path / "brew"
    brew.touch()
    monkeypatch.setattr(homebrew, "BREW", str(brew))
    monkeypatch.setattr(homebrew, "_names", lambda user, *args: set(installed.get(" ".join(args), set())))

    me: str = pwd.getpwuid(os.geteuid()).pw_name
    ctx: nosarch.engine.setup.Context = nosarch.engine.setup.Context(
        setup=nosarch.engine.setup.Setup(homebrew_user=me), state=nosarch.engine.state.State(), dry_run=False
    )
    homebrew.run(ctx)


def test_a_dropped_tap_is_untapped_after_its_formulae_and_casks_are_removed(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # `brew untap` refuses while something from the tap is installed.
    _run(
        monkeypatch,
        tmp_path,
        {
            "tap": {"homebrew/core", "someone/tools"},
            "list --formula -1": {"tool"},
            "leaves --installed-on-request": {"tool"},
            "list --cask -1": {"app"},
        },
    )

    assert [call[1:] for call in box.argv] == [
        ["uninstall", "--formula", "tool"],
        ["autoremove"],
        ["upgrade", "--greedy", "--yes"],
        ["uninstall", "--cask", "app"],
        ["untap", "someone/tools"],
    ]


def test_brew_is_told_not_to_ask(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, str] | None] = []
    monkeypatch.setattr(
        nosarch.engine.command, "run", lambda cmd, *, user=None, env=None, capture=False: seen.append(env) or ""
    )

    homebrew._brew("alice", "install", "--formula", "tool")  # pyright: ignore[reportPrivateUsage]

    assert seen[0] is not None and seen[0]["HOMEBREW_NO_ASK"] == "1"
