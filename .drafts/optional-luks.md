# Draft: NosArch without LUKS encryption

Status: draft, not implemented. Nothing here is applied to a machine.

## Goal

Let NosArch apply to a machine whose root filesystem is not inside a LUKS container.

- **Btrfs stays required.** Snapper snapshots, the `@swap` subvolume, `btrfs filesystem mkswapfile` and the
  `rootflags=subvol=@` command line all assume it. This draft changes nothing about that.
- **LUKS stays supported and stays the default case.** A machine that has it must end up with the same files as today,
  so the dry run of an existing install shows no drift from this change.
- Today a root filesystem that is not on LUKS stops every run with an error that names the requirement (see
  [`luks_uuid.py`](../nosarch/utils/dotfile/luks_uuid.py)). Success for this draft is that error going away for
  unencrypted Btrfs, and a bad cmdline being impossible to write.

## What the code assumes today

Found with `grep -rniE 'luks|crypt|mapper|resume|sd-encrypt|rootflags|subvol'` over the repo.

| #   | Where                                                                                                                 | Assumption                                                                                                                                                                                                                               |
| :-- | :-------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | [`nosarch/utils/dotfile/luks_uuid.py`](../nosarch/utils/dotfile/luks_uuid.py)                                         | Finds the `crypto_LUKS` device under `/` and raises when there is none. Called from `SystemModule.file_variables()` as `%LUKS_UUID%`, so it runs on every dry run too.                                                                    |
| 2   | [`etc/default/limine`](../nosarch/dotfiles/system-root/etc/default/limine) `KERNEL_CMDLINE[default]`                  | `rd.luks.name=%LUKS_UUID%=cryptroot root=/dev/mapper/cryptroot`: unlocks the container and names the mapper. Without LUKS the kernel would wait for a device that never appears.                                                         |
| 3   | the same line                                                                                                         | `rootflags=subvol=@` hard-codes the root subvolume name. It is a Btrfs assumption, not a LUKS one, but it is wrong for any layout whose root subvolume is not `@`.                                                                         |
| 4   | [`system.py`](../nosarch/definition/modules/system.py) `_resume_params()`                                             | `resume=/dev/mapper/cryptroot resume_offset=…`: the resume device is the decrypted mapper. Both the real value and the dry-run placeholder name it.                                                                                       |
| 5   | [`etc/mkinitcpio.conf`](../nosarch/dotfiles/system-root/etc/mkinitcpio.conf) `HOOKS`                                  | `sd-encrypt` is in the hook list, after `plymouth` and `block`. The comment above it says the plymouth order exists so the unlock prompt can be drawn on the DRM device.                                                                  |
| 6   | [`nosarch.script`](../nosarch/dotfiles/system-root/usr/share/plymouth/themes/nosarch/nosarch.script)                  | The progress bar logic handles progress freezing "during drive decryption" and the password prompt (`global.password_shown`). With no prompt the code is dead weight, not broken. Check that boot still shows the bar.                    |
| 7   | `system.py` `system_packages()`                                                                                       | `cryptsetup` is installed unconditionally. It is cheap and has uses beyond the root; probably leave.                                                                                                                            |
| 8   | [`05-nosarch-package-backup.hook`](../nosarch/dotfiles/system-root/etc/pacman.d/hooks/05-nosarch-package-backup.hook) | `Target = cryptsetup` triggers a snapshot before cryptsetup changes. Harmless when it is not used; the entry can stay.                                                                                                                    |
| 9   | [`nosarch/utils/swapfile.py`](../nosarch/utils/swapfile.py)                                                           | Only checks that the root is Btrfs. The swapfile and `map-swapfile --resume-offset` work the same on or off LUKS. The offset is relative to the filesystem device, which is the one `resume=` has to name (row 4).                         |
| 10  | [`docs/user/manual-install.md`](../docs/user/manual-install.md)                                                       | The archinstall table says to choose LUKS under Disk Encryption, and the Requirements section says it is required.                                                                                                                        |
| 11  | [`README.md`](../README.md) Requirements                                                                              | States the LUKS requirement.                                                                                                                                                                                                              |
| 12  | `etc/default/limine` `ENABLE_UKI=yes` and `ENABLE_VERIFICATION=yes`                                                   | Not LUKS-specific. Without encryption the unencrypted ESP/`/boot` and the root are both readable offline, so the verification and any future Secure Boot signing matter more. Mention in the docs, no code change.                        |

`FIND_BOOTLOADERS`, the Snapper config (`SUBVOLUME="/"`) and `snapshots.create_subvolume()` are Btrfs-only and need no
change.

## Proposal

Detect rather than configure. The facts are on the machine, and a setting that can disagree with the disks is a way to
write an unbootable command line.

### 1. One description of the root

Replace `get_luks_uuid()` with a function that returns the root layout, read once:

```python
@dataclass(frozen=True)
class RootLayout:
    filesystem_uuid: str       # the Btrfs UUID, as `findmnt --output UUID --target /` reports it
    subvolume: str             # "@", from the `[/@]` suffix of `findmnt` or the `subvol=` mount option
    luks_uuid: str | None      # the crypto_LUKS parent's UUID, None when root is not encrypted
```

- `luks_uuid` comes from the code in `luks_uuid.py` today (`findmnt --nofsroot` then `lsblk --inverse --json`), returning
  `None` instead of raising when no `crypto_LUKS` device is found.
- `subvolume` removes the hard-coded `@` (row 3). A root mounted at the top level has an empty subvolume, and the
  `rootflags` parameter is then left out.
- It reads the live mounts, so it is wrong in a chroot. A dry run and a real run happen on the booted system, so this is
  fine, and the tests can feed it `findmnt` and `lsblk` text.

### 2. Build the kernel parameters in Python, not in the dotfile

The Limine file keeps `%ROOT_PARAMS%` and `%RESUME_PARAMS%`, and the module builds both:

| Root                           | `%ROOT_PARAMS%`                                                           | resume device in `%RESUME_PARAMS%` |
| :----------------------------- | :------------------------------------------------------------------------ | :--------------------------------- |
| LUKS (as today)                | `rd.luks.name=<luks uuid>=cryptroot root=/dev/mapper/cryptroot rootflags=subvol=@` | `/dev/mapper/cryptroot`            |
| No LUKS                        | `root=UUID=<btrfs uuid> rootflags=subvol=@`                               | `UUID=<btrfs uuid>`                |

The LUKS row has to produce byte-identical output to the current line. A test pins it, so an existing machine sees no
change.

### 3. The initramfs hook

`sd-encrypt` is harmless without a LUKS device: `systemd-cryptsetup-generator` has no `rd.luks.*` to act on. Two
choices:

- **Leave it in.** Simplest, one `mkinitcpio.conf` for both cases, one extra hook's worth of initramfs size.
- **Make it conditional.** `HOOKS=(... block %ENCRYPT_HOOK% filesystems fsck)`. A cleaner image, and a second
  variable that has to be right.

Recommendation: leave it in for the first version, and revisit when someone measures the cost. Changing `HOOKS` rebuilds
the initramfs, so it is not free to flip on a machine that already works.

### 4. Plymouth

Keep `plymouth` before `block`. The reason in the comment (a text-mode unlock prompt) disappears without LUKS, but the
ordering still gives the splash an early DRM device, which is what the theme wants regardless.

### 5. Documentation

- `manual-install.md`: LUKS becomes "recommended"; show the Disk Encryption row as optional and tell the reader what
  they give up (the offline-theft protection). Keep Btrfs and the subvolumes mandatory.
- `README.md`: reword Requirements.
- A new line in `docs/internal/` only if a trap appears that the code does not show; the resume-device rule (row 4,
  table above) is a candidate, as `resume=` naming the wrong device boots fine and silently fails to hibernate.

## Order of work

1. `RootLayout` and its parser with tests, no behaviour change. The LUKS path returns what `get_luks_uuid()` does.
2. `ROOT_PARAMS` and the resume device through `file_variables()`, with the byte-identical test on the LUKS side.
3. Remove the error for unencrypted roots. Test in a QEMU VM with an archinstall Btrfs install without encryption
   (`mise dryrun`, then a real `mise apply`, then reboot and, with `enable_swapfile`, hibernate and resume).
4. Docs.

## Open questions

1. **Detection or an option?** Detection cannot tell "unencrypted on purpose" from "encrypted and the lookup failed",
   such as `lsblk` missing. Should a failed lookup stay an error, with only a clean "no `crypto_LUKS` parent" meaning
   unencrypted? (This draft assumes yes.)
2. **Several LUKS parents.** A Btrfs filesystem across two encrypted disks needs an `rd.luks.name=` per container. Today
   the first one found wins. Support it, or reject it with a clear error?
3. **Root layouts that are neither.** LUKS under LVM, or LVM under LUKS: `lsblk --inverse` still finds the container, but
   `root=` names the LVM volume, not the filesystem UUID. Out of scope, or reject?
4. **The `cryptroot` mapper name** is chosen by NosArch in the command line, so it is consistent, but an install whose
   initramfs was built by archinstall (`/etc/crypttab.initramfs`) may name it differently. Does anything else read the
   name?
5. **`sd-encrypt` in the unencrypted image.** Leave it, or make it conditional (section 3)?
6. **Hibernate without encryption** writes memory to disk in the clear. It is the user's choice, but should
   `enable_swapfile`'s description say so?
7. **Switching later.** A machine that gets LUKS added, or loses it, after NosArch was applied: the next run rewrites the
   cmdline and rebuilds the entries. Is that acceptable, or should it warn first, given a wrong cmdline is unbootable?
8. **Secure Boot and UKI** are not part of this, but an unencrypted root makes `ENABLE_VERIFICATION` and signing worth
   a sentence in the docs. Does NosArch want to say more?
9. **Where do these drafts go when they are done?** `.drafts/` is tracked so the design is reviewable, and an
   implemented draft should be deleted or turned into a short internal page, following AGENTS.md on what belongs
   in `docs/internal/`.
