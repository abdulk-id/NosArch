#!/bin/sh
# Managed by NosArch
#
# Keeps the Arch and AUR packages in the user's config in step with pacman. Its hooks run it as root with the package
# names on stdin: `nosarch-record-packages.sh installed|removed <user>`.

set -eu

SELF=/usr/local/bin/util/nosarch-record-packages.sh
CONFIG_COMMAND=/usr/local/bin/nosarch/nosarch-config

# The config is the user's file, so it is never written as root.
as_user() {
    user=$1
    shift
    home=$(getent passwd "$user" | cut --delimiter=: --fields=6)
    runuser --user "$user" -- env --unset=SUDO_USER HOME="$home" "$@"
}

# Adds those of the packages that are still installed because someone asked for them.
record() {
    user=$1
    shift

    # paru and yay install with `pacman -U` and mark the dependencies afterwards, so the install reasons are only
    # right once they have exited.
    while pgrep --exact 'pacman|paru|yay' >/dev/null; do
        sleep 1
    done

    wanted=$(printf '%s\n' "$@")

    for source in arch:--native aur:--foreign; do
        # Unrequired twice: a package that is only an optional dependency was still asked for.
        explicit=$(pacman --query --quiet --explicit --unrequired --unrequired "${source#*:}" || true)
        # NosArch's own package is installed by hand and is not declared.
        names=$(printf '%s\n' "$explicit" | grep --fixed-strings --line-regexp "$wanted" |
            grep --invert-match --line-regexp nosarch || true)

        if [ -n "$names" ]; then
            # shellcheck disable=SC2086  # Package names have no spaces.
            as_user "$user" "$CONFIG_COMMAND" add "packaging.${source%:*}.install-packages" $names
        fi
    done
}

main() {
    action=$1
    user=$2
    shift 2

    # Apply installs and removes what is declared, which is not for the user's config.
    [ -z "${NOSARCH_APPLY:-}" ] || return 0

    case "$action" in
        installed)
            # In the background: the transaction, and whatever started it, has to finish first.
            # shellcheck disable=SC2046
            systemd-run --quiet --collect "$SELF" record "$user" $(cat)
            ;;
        record)
            record "$user" "$@"
            ;;
        removed)
            names=$(cat)
            for source in arch aur; do
                # shellcheck disable=SC2086
                as_user "$user" "$CONFIG_COMMAND" remove "packaging.$source.install-packages" $names
            done
            ;;
    esac
}

main "$@"
