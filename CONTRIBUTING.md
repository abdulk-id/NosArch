# Contributing to NosArch

NosArch is in the early stages and its conventions are still evolving.

Issues are for bugs. Take ideas and questions to [Discussions](https://github.com/abdulk-id/NosArch/discussions).

## Working on NosArch

See [development](docs/operations/development.md) for setup and testing, and [releasing](docs/operations/release.md).

## Commit Messages

Write commit messages in the following format: `Area: Action summary`

All recognised areas:

- `Engine`: Changes to the deployment engine in `nosarch/engine/`.
- `Source`: Changes to `nosarch/definition/source.py`.
- `Config`: Changes to the user settings in `nosarch/definition/user_config.py`.
- A module, for changes in its definition code or dotfiles: `System`, `Desktop`, `Theming`, `Homebrew`, `Flatpak`,
  `Basic Setup`, `AI`, `Creative`, `Dev` or `Gaming`.
- `CLI`: Changes targeting user-facing CLI and shell-scripts in multiple modules.
- `Tests`: Changes to tests alone.
- `Cleanup`: Tidying that does not change behaviour.
- `Repo`: Repository changes such as documentation, repo config files (`.gitignore` etc.), `opencode.jsonc` etc.

Add an area here before using a new one.
