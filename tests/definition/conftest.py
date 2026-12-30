"""The real definition, built for a made-up machine that has every piece of hardware and every setting switched on."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from typing import Any, NoReturn

import pytest

import nosarch.definition.modules.desktop.module
import nosarch.definition.modules.system.luks_uuid
import nosarch.definition.modules.system.swapfile
import nosarch.definition.modules.system.wireless_regdom
import nosarch.definition.shared.hardware.chassis_type
import nosarch.definition.shared.hardware.cpu_vendor
import nosarch.definition.shared.hardware.firmware_vendors
import nosarch.definition.shared.hardware.gpu_vendor
import nosarch.definition.shared.hardware.thunderbolt
import nosarch.definition.source
import nosarch.engine
import nosarch.engine.command
from nosarch.definition.user_config import UserConfigReader, field_json_name, read_into

USERNAME: str = "alice"


def _config(*, enabled: bool) -> UserConfigReader:
    """Every flag and every choice on, or only the required settings."""
    if not enabled:
        return read_into(UserConfigReader, {"user": {"username": USERNAME}})

    def everything(cls: type) -> dict[str, Any]:
        from dataclasses import fields, is_dataclass
        from typing import get_origin, get_type_hints

        from nosarch.definition.user_config import Option

        result: dict[str, Any] = {}
        hints: dict[str, Any] = get_type_hints(cls)
        for config_field in fields(cls):
            if config_field.metadata.get("skip"):
                continue
            hint: Any = hints[config_field.name]
            key: str = field_json_name(config_field)
            if is_dataclass(hint):
                result[key] = everything(hint)
            elif hint is bool:
                result[key] = True
            elif get_origin(hint) is list:
                choices = config_field.metadata.get("choices") or ("example-package",)
                result[key] = [choice.value if isinstance(choice, Option) else choice for choice in choices]
            elif get_origin(hint) is dict:
                result[key] = {f"example-{config_field.name.replace('_', '-')}": "stable"}
            else:
                result[key] = USERNAME if config_field.name == "username" else "example"
        return result

    return read_into(UserConfigReader, everything(UserConfigReader))


def _no_commands(*args: object, **kwargs: object) -> NoReturn:
    raise AssertionError(
        f"Declaring ran a command: {args}. Declarations must be read-only, so a dry run needs no root."
    )


def _stub_machine(monkeypatch: pytest.MonkeyPatch) -> None:
    gpu = nosarch.definition.shared.hardware.gpu_vendor
    vendors: set[str] = {gpu.INTEL, gpu.AMD, gpu.NVIDIA_GSP, gpu.NVIDIA_NON_GSP}
    monkeypatch.setattr(nosarch.definition.modules.desktop.module, "_gpu_vendors", vendors)
    for module, name, value in (
        (nosarch.definition.shared.hardware.chassis_type, "is_laptop", True),
        (nosarch.definition.shared.hardware.chassis_type, "has_battery", True),
        (nosarch.definition.shared.hardware.cpu_vendor, "is_cpu_intel", True),
        (nosarch.definition.shared.hardware.cpu_vendor, "is_cpu_amd", False),
        (nosarch.definition.shared.hardware.cpu_vendor, "is_intel_hybrid", True),
        (nosarch.definition.shared.hardware.thunderbolt, "is_thunderbolt_present", True),
        (nosarch.definition.shared.hardware.firmware_vendors, "get_firmware_packages", {"linux-firmware"}),
        (nosarch.definition.modules.system.luks_uuid, "get_luks_uuid", "0000-luks"),
        (nosarch.definition.modules.system.wireless_regdom, "get_wireless_regdom_contents", 'WIRELESS_REGDOM="US"\n'),
        (nosarch.definition.modules.system.swapfile, "exists", True),
        (nosarch.definition.modules.system.swapfile, "get_resume_offset", "1234"),
    ):
        monkeypatch.setattr(module, name, lambda *args, _value=value: _value)

    for name in ("run", "check_output", "check_call", "call", "Popen"):
        monkeypatch.setattr(subprocess, name, _no_commands)
    monkeypatch.setattr(nosarch.engine.command, "run", _no_commands)


@pytest.fixture
def build(monkeypatch: pytest.MonkeyPatch) -> Callable[..., nosarch.engine.Setup]:
    """`build(enabled=True)` is `source.setup()` for a config with everything on, or everything off."""
    _stub_machine(monkeypatch)

    def build_setup(*, enabled: bool = True) -> nosarch.engine.Setup:
        config: UserConfigReader = _config(enabled=enabled)
        monkeypatch.setattr(UserConfigReader, "load", classmethod(lambda cls, config_file_path=None: config))
        return nosarch.definition.source.setup()

    return build_setup
