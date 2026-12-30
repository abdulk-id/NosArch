"""Deleting what a switched-off module left behind."""

from pathlib import Path

import pytest

import nosarch.definition.shared.leftovers
import nosarch.engine.output


def test_nothing_left_asks_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(nosarch.engine.output, "prompt_confirm", lambda message, default: pytest.fail("asked"))

    assert not nosarch.definition.shared.leftovers.confirm_delete("notice", [], warning="warning", question="?")


def test_delete_removes_a_link_and_not_its_target(tmp_path: Path) -> None:
    kept: Path = tmp_path / "kept"
    kept.mkdir()
    link: Path = tmp_path / "link"
    link.symlink_to(kept)
    dangling: Path = tmp_path / "dangling"
    dangling.symlink_to(tmp_path / "gone")
    folder: Path = tmp_path / "folder"
    (folder / "inside").mkdir(parents=True)
    paths: list[Path] = [link, dangling, folder, tmp_path / "missing"]

    present: list[Path] = nosarch.definition.shared.leftovers.existing(paths)
    nosarch.definition.shared.leftovers.delete(present)

    assert present == [link, dangling, folder]
    assert sorted(tmp_path.iterdir()) == [kept]
