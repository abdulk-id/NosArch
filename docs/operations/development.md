# Development

`mise setup` sets up the workspace. `mise tasks` lists all tasks. Commands for working on NosArch are tasks in
[`mise.toml`](../../mise.toml): add one there, and have workflows, hooks and scripts run it.

## NosArch Works

Set `advanced.enable_nosarch_works` to `true` in `~/.nosarch_config.json` to install the tools for working on NosArch
(`shellcheck`, `python-pytest`, `namcap`, `lynis`, and others; see
[`system/module.py`](../../nosarch/definition/modules/system/module.py)).

## Testing

Test on a machine running NosArch, with `advanced.enable_nosarch_works` set, which installs `python-pytest` and
`shellcheck`. A QEMU VM for machines that do not run NosArch is planned and does not exist yet.

- Shell scripts: `mise shellcheck`.
- Hyprland configs: `mise test` has Hyprland check them as they would be deployed. It is skipped where Hyprland is
  not installed, which includes CI.
- Definition code: `mise dryrun`. Without a state file, a dry run treats every module as newly enabled.
- Engine: `mise test-engine` runs against a scratch directory without root. Most tests are real runs, some are dry
  runs, and the `box` fixture records commands instead of running them. `mise test-engine-root` runs the tests that
  chown or switch user, in a user namespace that fakes root.
- Config schema: settings are defined on the classes in `nosarch/definition/user_config.py`. After changing one, run
  `mise config-schema` to refresh `config.schema.json`; `mise test-config` fails when the file is stale.
- Everything: `mise test-all`.
- What CI runs ([`check.yml`](../../.github/workflows/check.yml)): `mise check`. It leaves out the root tests.
- The pacman package: `mise pkg-arch`, then inspect it as in [releasing](release.md#the-package).
