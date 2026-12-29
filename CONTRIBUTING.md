# Contributing to NosArch

NosArch is in the early stages and its conventions are still evolving.

## Commit Messages

Write commit messages in the following format: `Area: Action summary`

Areas:

- `Engine`: Changes to the deployment engine in `nosarch/engine/`.
- `Source`: Changes to `nosarch/definition/source.py`.
- `<Module-Name>`: Changes in the definition code or dotfiles of a module.
- `Repo`: Repository changes such as documentation, repo config files (`.gitignore` etc.), `opencode.jsonc` etc.
- `CLI`: Changes targeting user-facing CLI and shell-scripts in multiple modules.

## Working on NosArch

See [development](docs/operations/development.md) for setup and testing, and [releasing](docs/operations/release.md).
