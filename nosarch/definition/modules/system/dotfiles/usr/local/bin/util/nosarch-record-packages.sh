#!/bin/sh
# Managed by NosArch
#
# Keeps the Arch and AUR packages in the user's config in step with pacman. Its hooks run it as root with the package
# names on stdin: `nosarch-record-packages.sh installed|removed <user>`.

set -eu

SELF=/usr/local/bin/util/nosarch-record-packages.sh
CONFIG_COMMAND=/usr/local/bin/nosarch/nosarch-config
# What each module declared at the last apply. World-readable.
STATE_FILE=/var/lib/nosarch/state.json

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

# Says which of the removed packages apply is going to install again.
warn_declared() {
    [ -f "$STATE_FILE" ] || return 0

    # The user's own list is left out: the removal has already been taken out of it.
    jq --raw-output '.declared | to_entries[] | select(.key != "user_defined") | .key as $module
        | [.value.pacman, .value.aur, .value.custom] | add // [] | .[] | select(IN($ARGS.positional[]))
        | "warning: \(.) is declared by the \($module) module, so the next apply installs it again."
            + if $module | endswith("_setup") then " To keep it off, change that setup in your NosArch config."
              else "" end' "$STATE_FILE" --args "$@"
}

main() {
    action=$1
    user=$2
    shift 2

    case "$action" in
        installed)
            # Apply installs what is declared, which is not for the user's config.
            [ -z "${NOSARCH_APPLY:-}" ] || return 0

            # In the background: the transaction, and whatever started it, has to finish first.
            # shellcheck disable=SC2046
            systemd-run --quiet --collect "$SELF" record "$user" $(cat)
            ;;
        record)
            record "$user" "$@"
            ;;
        removed)
            # During apply too: it can replace a listed package with a declared one, which would otherwise swap back.
            names=$(cat)
            for source in arch aur; do
                # shellcheck disable=SC2086
                as_user "$user" "$CONFIG_COMMAND" remove "packaging.$source.install-packages" $names
            done

            if [ -z "${NOSARCH_APPLY:-}" ]; then
                # shellcheck disable=SC2086
                warn_declared $names
            fi
            ;;
    esac
}

main "$@"
