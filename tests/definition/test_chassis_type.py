"""Battery detection from /sys/class/power_supply."""

from pathlib import Path

import nosarch.definition.shared.hardware.chassis_type as chassis_type


def _supply(root: Path, name: str, kind: str, scope: str | None = None) -> None:
    device: Path = root / name
    device.mkdir()
    (device / "type").write_text(kind + "\n")
    if scope is not None:
        (device / "scope").write_text(scope + "\n")


def test_no_power_supply_directory(tmp_path: Path) -> None:
    assert not chassis_type.has_battery(tmp_path / "missing")


def test_mains_only(tmp_path: Path) -> None:
    _supply(tmp_path, "AC", "Mains")
    assert not chassis_type.has_battery(tmp_path)


def test_laptop_battery_without_scope(tmp_path: Path) -> None:
    _supply(tmp_path, "BAT0", "Battery")
    assert chassis_type.has_battery(tmp_path)


def test_laptop_battery_with_system_scope(tmp_path: Path) -> None:
    _supply(tmp_path, "BAT0", "Battery", "System")
    assert chassis_type.has_battery(tmp_path)


def test_wireless_mouse_is_not_a_battery(tmp_path: Path) -> None:
    _supply(tmp_path, "hid-aa:bb:cc:dd:ee:ff-battery", "Battery", "Device")
    assert not chassis_type.has_battery(tmp_path)


def test_peripheral_next_to_a_system_battery(tmp_path: Path) -> None:
    _supply(tmp_path, "hid-aa:bb:cc:dd:ee:ff-battery", "Battery", "Device")
    _supply(tmp_path, "BAT0", "Battery", "System")
    assert chassis_type.has_battery(tmp_path)
