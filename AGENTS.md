# NosArch

NosArch is an Arch Linux dotfile and system configuration repo, applied by its own engine (`nosarch/engine/`).
`nosarch/definition/source.py` builds the `Setup` from the modules in `nosarch/definition/modules/`.
Each module's folder holds its code and, in `dotfiles/`, its dotfiles, mirrored from the machine's `/`.

- Never apply: `mise apply`, and `python -m nosarch` without `--dry-run`, change this machine. Ask the user to run them.
- Check with `mise check`. For definition changes also run `mise dryrun` (NosArch machines only), and for engine changes
  `mise run test-all`, as CI skips the root tests.
- Commands for working on this repo are tasks in `mise.toml`. Workflows, hooks and scripts run the task.
- Put the reason for a choice in a short comment beside the code, and a rule in a test.
- Credit copied or adapted code with a source link.
- When text and code disagree, follow the code.
