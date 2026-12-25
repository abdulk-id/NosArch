#!/bin/sh
# Managed by NosArch

# Prints "true" and exits 0 while the screen is being shared, otherwise prints "false" and exits 1.

set -eu

is_screen_shared() {
    pw-dump | jq --exit-status '
        .[]
        | .info?.props?
        | select(
            .["media.class"] == "Video/Source"
            and .["stream.is-live"] == true
            and (
                (.["media.name"] // "") | startswith("xdp")
            )
        )
    ' >/dev/null
}

main() {
    if is_screen_shared; then
        echo "true"
    else
        echo "false"
        return 1
    fi
}

main
