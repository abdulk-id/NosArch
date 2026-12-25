"""Config values that are checked when the file is read."""

import pytest

from nosarch.definition.user_config import UserConfigReader, read_into


def _read(username: str) -> UserConfigReader:
    return read_into(UserConfigReader, {"user": {"username": username}})


@pytest.mark.parametrize("username", ["alice", "abdulk", "_svc", "a", "dev-user", "user_1", "a0"])
def test_valid_usernames(username: str) -> None:
    assert _read(username).user.username == username


@pytest.mark.parametrize(
    "username",
    ["../../etc", "a b", "x;rm -rf /", "", "Alice", "1user", "-user", "user$", "user\n", "a/b", "root", "$(id)", "é"],
)
def test_invalid_usernames(username: str) -> None:
    with pytest.raises(ValueError, match="user.username"):
        _read(username)
