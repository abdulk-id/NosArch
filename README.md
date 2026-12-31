# NosArch

NosArch is an Arch Linux dotfile and system configuration repo.

## Installing

On Arch Linux, [manual-install.md](docs/user/manual-install.md) installs NosArch from the newest dev build, as there is
no stable release yet. NosArch is alpha: every version is `0.x`, and an upgrade can break a machine.

## Usage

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

Applying does not upgrade installed packages; `nosarch-package update` does. Arch and AUR packages you install or
remove with any tool, and Flatpak apps through `nosarch-package`, are recorded in your config.
