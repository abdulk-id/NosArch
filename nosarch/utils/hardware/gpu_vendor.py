import re
import subprocess

import nosarch.engine.output

INTEL: str = "intel"
AMD: str = "amd"
NVIDIA_GSP: str = "nvidia_gsp"
NVIDIA_NON_GSP: str = "nvidia_non_gsp"

_PCI_VENDOR_INTEL: str = "8086"
_PCI_VENDOR_AMD: str = "1002"
_PCI_VENDOR_NVIDIA: str = "10de"

# `lspci -nn` line: `00:02.0 VGA compatible controller [0300]: Intel Corporation ... [8086:5917] (rev 07)`.
# PCI class 03xx is every display controller: VGA (0300), 3D (0302) and display (0380).
_DISPLAY_DEVICE: re.Pattern[str] = re.compile(
    r"^\S+ .*\[03[0-9a-f]{2}\]: (?P<name>.*) \[(?P<vendor>[0-9a-f]{4}):[0-9a-f]{4}\]"
)

# NVIDIA GPUs that run the open kernel modules: Turing and newer, which have the GSP firmware.
_NVIDIA_GSP: re.Pattern[str] = re.compile(
    r"GTX 16[0-9]{2}|"
    r"RTX [2-5][0-9]{3}|"
    r"RTX PRO [0-9]{4}|"
    r"Quadro RTX|"
    r"RTX A[0-9]{4}|"
    r"\bA[1-9][0-9]{2}\b|"
    r"\bH[1-9][0-9]{2}\b|"
    r"\bT4\b|"
    r"\bL[0-9]+\b",
    re.IGNORECASE,
)
# NVIDIA GPUs Pascal and older, which need the proprietary 580xx branch.
_NVIDIA_NON_GSP: re.Pattern[str] = re.compile(
    r"GTX (9[0-9]{2}|10[0-9]{2})|"
    r"GT 10[0-9]{2}|"
    r"Quadro [PM][0-9]{3,4}|"
    r"Quadro GV100|"
    r"MX *[0-9]+|"
    r"Titan (X|Xp|V)|"
    r"Tesla V100",
    re.IGNORECASE,
)


def _classify_nvidia(name: str) -> str | None:
    if _NVIDIA_GSP.search(name):
        return NVIDIA_GSP
    if _NVIDIA_NON_GSP.search(name):
        return NVIDIA_NON_GSP
    return None


def parse_gpu_vendors(lspci_output: str) -> set[str]:
    """The GPU vendors in `lspci -nn` output.

    Unknown vendors, such as virtual GPUs, are left out."""
    vendors: set[str] = set()

    for line in lspci_output.splitlines():
        match: re.Match[str] | None = _DISPLAY_DEVICE.match(line)
        if match is None:
            continue

        vendor_id: str = match.group("vendor").lower()
        if vendor_id == _PCI_VENDOR_INTEL:
            vendors.add(INTEL)
        elif vendor_id == _PCI_VENDOR_AMD:
            vendors.add(AMD)
        elif vendor_id == _PCI_VENDOR_NVIDIA:
            nvidia: str | None = _classify_nvidia(match.group("name"))
            if nvidia is not None:
                vendors.add(nvidia)

    # The two NVIDIA driver branches conflict. The 580xx branch also covers Turing and newer.
    if NVIDIA_GSP in vendors and NVIDIA_NON_GSP in vendors:
        vendors.discard(NVIDIA_GSP)

    return vendors


def get_gpu_vendors() -> set[str]:
    try:
        lspci_output: str = subprocess.check_output(["lspci", "-nn"], text=True)  # noqa: TID251 - read-only detection
    except (OSError, subprocess.CalledProcessError) as error:
        nosarch.engine.output.print_warning(f"Failed to get the GPU vendors from lspci: {error}")
        return set()

    return parse_gpu_vendors(lspci_output)
