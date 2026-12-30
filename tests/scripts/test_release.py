"""Release tags and package versions, and when the Release workflow runs."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scripts import release

REPO: Path = Path(__file__).resolve().parents[2]


def _plan(kind: str, *tags: str, version: str = "", next_version: str = "") -> release.Plan:
    arguments: release.Arguments = release.Arguments(kind, version, next_version, dry_run=True)
    return release.make_plan(arguments, list(tags), "20261114")


def test_the_first_dev_build_leads_to_0_1_0() -> None:
    plan: release.Plan = _plan("dev")
    assert (plan.tag, plan.package_version) == ("v0.1.0-dev-20261114-1", "0.1.0dev.20261114.1")


def test_a_dev_build_leads_to_the_next_minor_and_counts_the_days_builds() -> None:
    plan: release.Plan = _plan("dev", "v0.1.2", "v0.2.0-dev-20261114-1", "v0.2.0-dev-20261113-4")
    assert plan.tag == "v0.2.0-dev-20261114-2"


def test_a_package_version_has_no_hyphen() -> None:
    """pacman rejects one."""
    assert "-" not in _plan("dev").package_version
    assert "-" not in _plan("stable", version="0.3.0").package_version


@pytest.mark.parametrize("kind", ["stable", "dev"])
def test_a_release_has_to_be_newer_than_the_last_stable_one(kind: str) -> None:
    with pytest.raises(release.ReleaseError):
        _plan(kind, "v0.2.0", version="0.2.0", next_version="0.2.0" if kind == "dev" else "")


def test_only_a_person_starts_a_release() -> None:
    """A release is a decision: no push or schedule trigger."""
    workflow: str = (REPO / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    triggers: str = workflow.split("\non:\n", 1)[1].split("\n\n", 1)[0]
    assert re.findall(r"^ {4}(\w+):", triggers, flags=re.MULTILINE) == ["workflow_dispatch"]
