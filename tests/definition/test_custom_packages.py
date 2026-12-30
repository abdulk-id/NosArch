"""Replacing the cached custom package PKGBUILDs."""

from pathlib import Path

import pytest

import nosarch.definition.custom_packages as custom_packages


def _fake_fetch(monkeypatch: pytest.MonkeyPatch, content: str) -> None:
    monkeypatch.setattr(custom_packages, "_download", lambda revision: b"")

    def extract(archive: bytes, destination: str) -> None:
        packages: Path = Path(destination) / custom_packages.PACKAGES_SUBDIR
        packages.mkdir(parents=True)
        (packages / "PKGBUILD").write_text(content)

    monkeypatch.setattr(custom_packages, "_extract", extract)


@pytest.fixture
def cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    path: Path = tmp_path / "packages"
    monkeypatch.setattr(custom_packages, "CACHE_DIR", str(path))
    return path


def test_install_replaces_the_cache(monkeypatch: pytest.MonkeyPatch, cache: Path) -> None:
    (cache / custom_packages.PACKAGES_SUBDIR).mkdir(parents=True)
    (cache / custom_packages.PACKAGES_SUBDIR / "PKGBUILD").write_text("old")
    _fake_fetch(monkeypatch, "new")

    custom_packages._install("abc")

    assert (cache / custom_packages.PACKAGES_SUBDIR / "PKGBUILD").read_text() == "new"
    assert (cache / ".revision").read_text() == "abc\n"
    assert sorted(path.name for path in cache.parent.iterdir()) == ["packages"]


def test_install_with_no_cache_yet(monkeypatch: pytest.MonkeyPatch, cache: Path) -> None:
    _fake_fetch(monkeypatch, "new")

    custom_packages._install("abc")

    assert (cache / custom_packages.PACKAGES_SUBDIR / "PKGBUILD").read_text() == "new"


def test_failed_swap_keeps_the_old_cache(monkeypatch: pytest.MonkeyPatch, cache: Path) -> None:
    (cache / custom_packages.PACKAGES_SUBDIR).mkdir(parents=True)
    (cache / custom_packages.PACKAGES_SUBDIR / "PKGBUILD").write_text("old")
    _fake_fetch(monkeypatch, "new")

    real_rename = custom_packages.os.rename

    def rename(source: str, destination: str) -> None:
        # Fail only the rename that puts the new copy in place.
        if destination == str(cache) and source.endswith(".new"):
            raise OSError("no space")
        real_rename(source, destination)

    monkeypatch.setattr(custom_packages.os, "rename", rename)

    with pytest.raises(OSError, match="no space"):
        custom_packages._install("abc")

    assert (cache / custom_packages.PACKAGES_SUBDIR / "PKGBUILD").read_text() == "old"
    assert sorted(path.name for path in cache.parent.iterdir()) == ["packages"]


def test_failed_download_keeps_the_old_cache(monkeypatch: pytest.MonkeyPatch, cache: Path) -> None:
    (cache / custom_packages.PACKAGES_SUBDIR).mkdir(parents=True)
    (cache / custom_packages.PACKAGES_SUBDIR / "PKGBUILD").write_text("old")

    def broken(revision: str) -> bytes:
        raise RuntimeError("offline")

    monkeypatch.setattr(custom_packages, "_download", broken)

    with pytest.raises(RuntimeError):
        custom_packages._install("abc")

    assert (cache / custom_packages.PACKAGES_SUBDIR / "PKGBUILD").read_text() == "old"
