"""GPU vendor detection from `lspci -nn` output."""

import subprocess

import pytest

import nosarch.definition.shared.hardware.gpu_vendor as gpu_vendor

# Every sample has lines for devices that are not display controllers, as the real output does. They mention
# AMD, ATI and Intel on purpose: a vendor must come from a display-class device only.
_NOISE: str = """\
00:00.0 Host bridge [0600]: Advanced Micro Devices, Inc. [AMD] Root Complex [1022:1480]
00:1f.3 Audio device [0403]: Intel Corporation Sunrise Point-LP HD Audio [8086:9d71] (rev 21)
01:00.1 Audio device [0403]: NVIDIA Corporation GA107 High Definition Audio Controller [10de:2291] (rev a1)
02:00.0 Network controller [0280]: Intel Corporation Wireless 8265 / 8275 [8086:24fd] (rev 78)
03:00.0 Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL8111/8168 [10ec:8168] (rev 15)
04:00.0 USB controller [0c03]: Fresco Logic FL1100 USB 3.0 Host Controller [1b73:1100]
"""

_INTEL: str = "00:02.0 VGA compatible controller [0300]: Intel Corporation Kaby Lake-R GT2 [UHD Graphics 620] [8086:5917] (rev 07)\n"
_AMD: str = "06:00.0 VGA compatible controller [0300]: Advanced Micro Devices, Inc. [AMD/ATI] Cezanne [Radeon Vega Series / Radeon Vega Mobile Series] [1002:1638] (rev c5)\n"
_NVIDIA_GSP: str = (
    "01:00.0 3D controller [0302]: NVIDIA Corporation GA107M [GeForce RTX 3050 Mobile] [10de:25a2] (rev a1)\n"
)
_NVIDIA_NON_GSP: str = (
    "01:00.0 VGA compatible controller [0300]: NVIDIA Corporation GP107 [GeForce GTX 1050 Ti] [10de:1c82] (rev a1)\n"
)
_QEMU: str = "00:01.0 VGA compatible controller [0300]: Red Hat, Inc. Virtio 1.0 GPU [1af4:1050] (rev 01)\n"
_QEMU_STD: str = "00:02.0 VGA compatible controller [0300]: Device [1234:1111] (rev 02)\n"
_VMWARE: str = "00:0f.0 VGA compatible controller [0300]: VMware SVGA II Adapter [15ad:0405]\n"
_HYPER_V: str = "00:08.0 VGA compatible controller [0300]: Microsoft Corporation Hyper-V virtual VGA [1414:5353]\n"


@pytest.mark.parametrize(
    ("name", "lspci", "expected"),
    [
        ("intel", _INTEL, {"intel"}),
        ("amd", _AMD, {"amd"}),
        ("nvidia gsp", _NVIDIA_GSP, {"nvidia_gsp"}),
        ("nvidia non-gsp", _NVIDIA_NON_GSP, {"nvidia_non_gsp"}),
        ("intel + nvidia", _INTEL + _NVIDIA_GSP, {"intel", "nvidia_gsp"}),
        ("amd apu + nvidia", _AMD + _NVIDIA_GSP, {"amd", "nvidia_gsp"}),
        ("intel + old nvidia", _INTEL + _NVIDIA_NON_GSP, {"intel", "nvidia_non_gsp"}),
        ("two nvidia generations", _NVIDIA_GSP + _NVIDIA_NON_GSP, {"nvidia_non_gsp"}),
        ("qemu virtio", _QEMU, set()),
        ("qemu std vga", _QEMU_STD, set()),
        ("vmware", _VMWARE, set()),
        ("hyper-v", _HYPER_V, set()),
        ("no gpu", "", set()),
    ],
)
def test_parse_gpu_vendors(name: str, lspci: str, expected: set[str]) -> None:
    assert gpu_vendor.parse_gpu_vendors(_NOISE + lspci) == expected


def test_nvidia_machine_is_not_amd() -> None:
    # "Corporation" and "compatible" contain "ati", which once made every NVIDIA machine AMD.
    assert gpu_vendor.AMD not in gpu_vendor.parse_gpu_vendors(_NVIDIA_GSP)


def test_display_controller_class_is_matched() -> None:
    line: str = "00:02.0 Display controller [0380]: Intel Corporation Device [8086:7d55] (rev 08)\n"
    assert gpu_vendor.parse_gpu_vendors(line) == {"intel"}


def test_unrecognised_nvidia_model_is_left_out() -> None:
    line: str = "01:00.0 VGA compatible controller [0300]: NVIDIA Corporation Unknown Device [10de:ffff]\n"
    assert gpu_vendor.parse_gpu_vendors(line) == set()


def test_lspci_missing(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def missing(*args: object, **kwargs: object) -> str:
        raise FileNotFoundError("lspci")

    monkeypatch.setattr(subprocess, "check_output", missing)
    assert gpu_vendor.get_gpu_vendors() == set()
    assert "lspci" in capsys.readouterr().err


def test_lspci_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing(*args: object, **kwargs: object) -> str:
        raise subprocess.CalledProcessError(1, "lspci")

    monkeypatch.setattr(subprocess, "check_output", failing)
    assert gpu_vendor.get_gpu_vendors() == set()


def test_lspci_output_is_parsed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(subprocess, "check_output", lambda *args, **kwargs: _INTEL + _NVIDIA_GSP)
    assert gpu_vendor.get_gpu_vendors() == {"intel", "nvidia_gsp"}
