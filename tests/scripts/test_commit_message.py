"""The commit subject format."""

import pytest

from scripts import check_commit_message


@pytest.mark.parametrize(
    "message", ["Engine: Reject two modules with one name\n\nBody.", "Basic Setup: Less packages", "Merge branch 'x'"]
)
def test_accepts(message: str) -> None:
    assert check_commit_message.problem(message) is None


@pytest.mark.parametrize("message", ["Small changes", "WIP", "engine: lower case area", "Engine:missing space", ""])
def test_rejects(message: str) -> None:
    assert check_commit_message.problem(message) is not None
