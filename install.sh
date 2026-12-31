#!/usr/bin/env bash
# Installs AllSet Launcher in the home folder, without a password. Run it again at any time.
#   wget -qO- https://raw.githubusercontent.com/holgua/allset-launcher/main/install.sh | bash
# It takes the newest stable version, or the newest alpha as long as there is no stable one. Always the newest alpha: ... | bash -s alpha
set -euo pipefail

main() {
    local web=${ALLSET_LAUNCHER_WEB:-https://github.com/holgua/allset-launcher} tag
    folder=$(mktemp -d)
    trap 'rm -rf "$folder"' EXIT
    if [[ ${1:-} == alpha ]] || ! wget -qO "$folder/allset-launcher" "$web/releases/latest/download/allset-launcher"; then
        tag=$(wget -qO- "$web/releases.atom" | grep -oE 'releases/tag/[0-9]+-alpha' | cut -d/ -f3 | sort -n | tail -1) || true
        wget -qO "$folder/allset-launcher" "$web/releases/download/$tag/allset-launcher" || failed
    fi
    python3 "$folder/allset-launcher" --version > /dev/null 2>&1 || failed # it didn't arrive complete
    python3 "$folder/allset-launcher" --install
    command -v lutris > /dev/null || flatpak info net.lutris.Lutris > /dev/null 2>&1 || echo "Lutris is still missing. Install it, then install Battle.net in it."
}

failed() {
    echo "The download went wrong, so nothing was changed. Try again later." >&2
    exit 1
}

main "$@" # the last line, so that half a download does nothing
