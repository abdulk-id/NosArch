# Releasing

A release is a GitHub release with two files: `nosarch-source.pkg.tar.zst` (the pacman package) and `SHA256SUMS`.
[`install.sh`](../../install.sh) downloads the package and runs `pacman -U` on it.

## Making a release

| Release | Command              | Is `releases/latest` |
| :------ | :------------------- | :------------------- |
| Stable  | `mise release 0.1.0` | yes                  |
| Dev     | `mise release dev`   | never                |

- **Locally**: Run the commands stated above. It needs Arch (`makepkg`), `gh`, `jq`, `mise`, `python` and `python-pytest`.
- **GitHub Actions**: Run the `release.yml` workflow from `master`, then pick `stable` or `dev`.

The release is made by [`release.py`](../../scripts/release.py) (both locally and on GitHub Actions). It:

1. Stops unless you are on `master`, the tree is clean, and `HEAD` is `origin/master`.
2. Works out the tag and the package version (below), and stops if the tag already exists.
3. Runs the tests, builds the package with `makepkg`, and writes the checksum.
4. Publishes the release as a draft, uploads the two files, and then publishes it.

`mise release --dry-run` does everything except step 4, and a failed check in step 1 only warns. Use it to try the
script on a branch. It keeps the build and prints there.

If the script stops during step 4, a draft release is left behind. Run it again, and it replaces the draft.

> **The release is a draft until the files are up**: `releases/latest` points at a release the moment it is published,
> and uploading takes time. Without the draft, an install in that window finds a release with no package.

## Versions

A stable version is `X.Y.Z`, tagged `vX.Y.Z`.

A dev build is a GitHub prerelease named for the stable version it leads to, then the date and the day's count:

- The date is `yyyymmdd`, so names sort in order.
- The count is how many dev builds for that version were made that day.
- The version it leads to is the latest stable version with its minor bumped (or `0.1.0` before the first release).
    - `mise release dev --next 0.1.1` names another one.
- Example: `v0.1.0-dev-20261114-1`

The script passes the version to [`PKGBUILD`](../../packaging/arch/PKGBUILD), and pacman rejects a hyphen in a
version, so the dev build above is `0.2.0dev.20261114.1`. It sorts before `0.2.0` and after the previous stable
version.

A build made with `mise pkg-arch` is `0.0.0.rN.gSHA`.

## Installing

```sh
# the latest stable version
curl -fsSL https://raw.githubusercontent.com/abdulk-id/NosArch/master/install.sh | sh
# the latest dev build
curl -fsSL https://raw.githubusercontent.com/abdulk-id/NosArch/master/install.sh | sh -s -- --dev
# specific version
curl -fsSL https://raw.githubusercontent.com/abdulk-id/NosArch/master/install.sh | sh -s -- v0.2.0-dev-20261114-1
```

Editing `install.sh` changes the installer for every release, including ones already published. The package it
downloads is still the package from that release.

The installer also writes the smallest `~/.nosarch_config.json` NosArch accepts, if there is none. An existing config
is never overwritten. A plain root login writes nothing.

`tests/definition/test_installer_config.py` fails when the installer's config doesn't load.

## The package

The package installs the `nosarch/` tree to `/usr/lib/nosarch/nosarch/` and a launcher to `/usr/bin/nosarch-apply`.
After `pacman -Syu` the package would stop importing. The engine has no dependencies, so the tree runs where it is,
and `__main__.py` already puts its parent on the path and restarts itself as root by file path.

The files are tracked and not-ignored files under `nosarch/`, so a local build includes a new file before it is
committed and no build includes a cache.

`mise pkg-arch` builds the package from the checkout.

## Trust

`SHA256SUMS` catches a corrupted or truncated download. It does not catch a replaced release: whoever can replace the
package can replace the checksum. If that matters later, sign the package with GPG or publish GitHub build
attestations.
