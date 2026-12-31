"""The foreign package step: the installer package stays, and pacman does not prompt."""

from __future__ import annotations

import os
from pathlib import Path

import harness
import pytest

import nosarch.engine.aur
import nosarch.engine.output
import nosarch.engine.pacman_db
import nosarch.engine.setup
import nosarch.engine.state
from nosarch.engine.steps import aur, pacman

STEPS: tuple[str, ...] = ("aur",)


def _installed(*packages: nosarch.engine.pacman_db.LocalPackage) -> dict[str, nosarch.engine.pacman_db.LocalPackage]:
    return {package.name: package for package in packages}


def _package(
    name: str, *, explicit: bool = True, required_by: set[str] | None = None
) -> nosarch.engine.pacman_db.LocalPackage:
    return nosarch.engine.pacman_db.LocalPackage(
        name, "1.0.0-1", explicit=explicit, native=False, required_by=required_by or set()
    )


def _block_aur(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(self: nosarch.engine.aur.Rpc, url: str) -> dict:
        raise AssertionError(url)

    monkeypatch.setattr(nosarch.engine.aur.Rpc, "_request", fail)


def test_the_installer_package_is_kept_and_another_foreign_package_is_removed(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch
) -> None:
    _block_aur(monkeypatch)
    monkeypatch.setattr(
        nosarch.engine.pacman_db, "local_packages", lambda: _installed(_package("nosarch"), _package("spotify"))
    )

    box.apply(box.rec("m"), steps=STEPS)

    assert box.argv == [["pacman", "-Rs", "--noconfirm", "spotify"]]


def test_a_dependency_of_the_installer_package_is_demoted_instead_of_removed(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch
) -> None:
    _block_aur(monkeypatch)
    monkeypatch.setattr(
        nosarch.engine.pacman_db,
        "local_packages",
        lambda: _installed(_package("nosarch"), _package("helper", required_by={"nosarch"})),
    )

    box.apply(box.rec("m"), steps=STEPS)

    assert box.argv == [["pacman", "-D", "--asdeps", "helper"]]


def test_the_installer_package_is_kept_when_it_was_installed_as_a_dependency(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch
) -> None:
    _block_aur(monkeypatch)
    monkeypatch.setattr(
        nosarch.engine.pacman_db, "local_packages", lambda: _installed(_package("nosarch", explicit=False))
    )

    box.apply(box.rec("m"), steps=STEPS)

    assert box.argv == []


class _DeclaresPacman(harness.Rec):
    def __init__(self, log: list[str], names: set[str]) -> None:
        super().__init__("m", log)
        self._names: set[str] = names

    @pacman.packages
    def pkgs(self) -> set[str]:
        return set(self._names)


def test_a_pacman_package_that_looks_foreign_is_not_removed(box: harness.Box, monkeypatch: pytest.MonkeyPatch) -> None:
    # Its repository dropped it, or that repository's database is missing, so pacman lists it as foreign.
    _block_aur(monkeypatch)
    monkeypatch.setattr(
        nosarch.engine.pacman_db,
        "local_packages",
        lambda: _installed(_package("steam"), _package("steam-runtime", explicit=False, required_by={"steam"})),
    )

    box.apply(_DeclaresPacman(box.log, {"steam"}), steps=STEPS)

    assert box.argv == []


def test_the_step_stops_when_pacman_cannot_list_native_packages(box: harness.Box) -> None:
    # `pacman -Qqn` exits 1 with no output when no sync database exists. Every package would look foreign.
    box.commands.fail("pacman", "-Qqn")

    with pytest.raises(RuntimeError, match="sync databases"):
        box.apply(box.rec("m"), steps=STEPS)

    assert box.argv == [["pacman", "-Qqn"]]


# --- Review without a terminal ----------------------------------------------------------------------------------------
@pytest.fixture
def no_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(nosarch.engine.output, "interactive", lambda: False)


class _DeclaresAur(harness.Rec):
    def __init__(self, log: list[str], names: set[str]) -> None:
        super().__init__("m", log)
        self._names: set[str] = names

    @aur.packages
    def pkgs(self) -> set[str]:
        return set(self._names)


def _aur_answers(monkeypatch: pytest.MonkeyPatch, info: list[dict], providers: tuple[str, ...] = ()) -> None:
    def answer(self: nosarch.engine.aur.Rpc, url: str) -> dict:
        if "/search/" in url:
            return {"results": [{"Name": name} for name in providers]}
        return {"results": [entry for entry in info if f"={entry['Name']}" in url]}

    monkeypatch.setattr(nosarch.engine.aur.Rpc, "_request", answer)


def _host_build(tmp_path: Path) -> nosarch.engine.setup.AurSettings:
    return nosarch.engine.setup.AurSettings(
        build_dir=str(tmp_path / "build"), package_cache_dir=str(tmp_path / "packages"), clean_chroot=False
    )


def _builds_foo(box: harness.Box, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """`foo` 1-1 in the AUR at commit abc123, not installed, and a makepkg that produces its package file."""
    (tmp_path / "var-tmp").mkdir()
    monkeypatch.setattr(nosarch.engine.aur, "_SOURCES_PARENT", str(tmp_path / "var-tmp"))
    _aur_answers(monkeypatch, [{"Name": "foo", "PackageBase": "foo", "Version": "1-1"}])
    monkeypatch.setattr(nosarch.engine.pacman_db, "local_packages", dict)
    box.commands.answer("git", "-C", output="abc123\n")

    def package(cmd: list[str]) -> None:
        (tmp_path / "build" / "foo").mkdir(parents=True, exist_ok=True)
        (tmp_path / "build" / "foo" / "foo-1-1-any.pkg.tar.zst").touch()

    box.commands.on("makepkg", effect=package)


@pytest.mark.usefixtures("no_terminal")
def test_a_new_aur_commit_is_not_built_or_recorded_without_a_terminal(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Without a terminal the prompts take their default of yes, which would build the PKGBUILD unread.
    _builds_foo(box, monkeypatch, tmp_path)

    with pytest.raises(nosarch.engine.aur.AurError, match="--aur-noconfirm"):
        box.apply(_DeclaresAur(box.log, {"foo"}), steps=STEPS, aur=_host_build(tmp_path))

    assert not any(argv[0] == "makepkg" for argv in box.argv)
    assert box.state().aur_reviewed == {}  # pyright: ignore[reportOptionalMemberAccess]


@pytest.mark.usefixtures("no_terminal")
def test_a_reviewed_aur_commit_builds_without_a_terminal(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    nosarch.engine.state.State(aur_reviewed={"foo": "abc123"}).save()
    _builds_foo(box, monkeypatch, tmp_path)

    box.apply(_DeclaresAur(box.log, {"foo"}), steps=STEPS, aur=_host_build(tmp_path))

    assert ["makepkg", "--noconfirm", "--cleanbuild"] in box.argv
    assert ["pacman", "-D", "--asexplicit", "foo"] in box.argv


@pytest.mark.usefixtures("no_terminal")
def test_a_dependency_with_several_providers_is_not_chosen_without_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    _aur_answers(monkeypatch, [], providers=("evil-libfoo", "libfoo-git"))
    resolver: nosarch.engine.aur.Resolver = nosarch.engine.aur.Resolver(
        nosarch.engine.aur.Rpc(), {}, host_satisfies=False
    )

    with pytest.raises(nosarch.engine.aur.AurError, match="evil-libfoo, libfoo-git"):
        resolver._foreign_provider("libfoo")  # pyright: ignore[reportPrivateUsage]


@pytest.mark.usefixtures("no_terminal")
def test_sources_download_into_a_temporary_directory_the_build_user_owns(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # AppArmor's curl profile denies writes outside home and the temporary directories, and to files of other users.
    nosarch.engine.state.State(aur_reviewed={"foo": "abc123"}).save()
    _builds_foo(box, monkeypatch, tmp_path)

    box.apply(_DeclaresAur(box.log, {"foo"}), steps=STEPS, aur=_host_build(tmp_path))

    build: harness.Call = next(call for call in box.commands.calls if call.argv[0] == "makepkg")
    assert build.env is not None
    sources: str = build.env["SRCDEST"]
    assert os.path.dirname(sources) == str(tmp_path / "var-tmp")
    assert ["chown", "nobody", sources] in box.argv
    assert not os.path.exists(sources)


def test_apply_does_not_upgrade_an_installed_foreign_package(box: harness.Box, monkeypatch: pytest.MonkeyPatch) -> None:
    _block_aur(monkeypatch)
    monkeypatch.setattr(nosarch.engine.pacman_db, "local_packages", lambda: _installed(_package("foo")))

    box.apply(_DeclaresAur(box.log, {"foo"}), steps=STEPS)

    assert box.argv == []


def test_a_custom_package_listed_as_an_aur_package_is_built_from_its_recipe(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # `packaging.aur.install-packages` holds custom packages too: nosarch-package records them there.
    (tmp_path / "var-tmp").mkdir()
    monkeypatch.setattr(nosarch.engine.aur, "_SOURCES_PARENT", str(tmp_path / "var-tmp"))
    monkeypatch.setattr(nosarch.engine.aur.Rpc, "_request", lambda self, url: {"results": []})
    monkeypatch.setattr(nosarch.engine.pacman_db, "local_packages", dict)
    source: Path = tmp_path / "repo" / "tool-nosarch"
    source.mkdir(parents=True)
    box.commands.answer(
        "makepkg", "--printsrcinfo", output="pkgbase = tool-nosarch\npkgver = 2\npkgrel = 1\npkgname = tool-nosarch\n"
    )

    def package(cmd: list[str]) -> None:
        if "--printsrcinfo" not in cmd:
            (tmp_path / "build" / "tool-nosarch" / "tool-nosarch-2-1-any.pkg.tar.zst").touch()

    box.commands.on("makepkg", effect=package)
    settings: nosarch.engine.setup.AurSettings = _host_build(tmp_path)
    settings.confirm_builds = False
    settings.custom_pkgbuild_dir = lambda name, fetch: str(source) if name == "tool-nosarch" else None

    box.apply(_DeclaresAur(box.log, {"tool-nosarch"}), steps=STEPS, aur=settings)

    assert ["pacman", "-D", "--asexplicit", "tool-nosarch"] in box.argv


@pytest.mark.usefixtures("no_terminal")
def test_an_unknown_package_does_not_stop_the_others(
    box: harness.Box, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    nosarch.engine.state.State(aur_reviewed={"foo": "abc123"}).save()
    _builds_foo(box, monkeypatch, tmp_path)

    box.apply(_DeclaresAur(box.log, {"foo", "built-by-hand"}), steps=STEPS, aur=_host_build(tmp_path))

    assert ["pacman", "-D", "--asexplicit", "foo"] in box.argv
    output = capsys.readouterr()
    assert "built-by-hand" in output.out + output.err
