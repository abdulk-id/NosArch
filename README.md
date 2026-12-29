# NosArch

NosArch is an Arch Linux dotfile and system configuration repo, applied by its own engine.

Custom packages are built from PKGBUILDs in [NosArch-Packages](https://github.com/abdulk-id/NosArch-Packages).

## Requirements

- A Btrfs root filesystem, with the subvolume layout in the [manual install guide](docs/user/manual-install.md).
- LUKS disk encryption, with the root filesystem inside the LUKS container. NosArch reads the container's UUID for the
  kernel command line, and a root filesystem that is not on LUKS stops every run, a dry run included, with an error
  naming this requirement.
- The Limine bootloader.

Installs without LUKS are not supported yet. A [design draft](.drafts/optional-luks.md) covers making it optional.
Btrfs stays required.

## Installing

On Arch Linux, [manual-install.md](docs/user/manual-install.md) installs NosArch from the newest dev build, as there is
no stable release yet. NosArch is alpha: every version is `0.x`, and an upgrade can break a machine.

## Usage

This is for working on NosArch from a checkout.

1. Install `git` and `python`.
2. Clone this repository:

    ```sh
    git clone https://github.com/abdulk-id/NosArch ~/NosArch
    ```

3. Configure NosArch in `~/.nosarch_config.json`. Use [`config.schema.json`](config.schema.json) for validating the
   config JSON.
4. From `~/NosArch`, apply the configuration:

    ```sh
    python -m nosarch  # re-runs itself with sudo
    ```

    To see what changes would be made without applying them:

    ```sh
    python -m nosarch --dry-run
    ```
