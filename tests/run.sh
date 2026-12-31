#!/usr/bin/env bash
# Plays every situation in tests/drive.py on real Bazzite and Mint systems, each in a container of its own. Needs Docker and about 25 GB.
#   tests/run.sh                          everything
#   tests/run.sh mint22 start password    one system, some situations
# OUT=<folder> keeps the pictures, which only Mint makes.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ ! -d .git || $(git config core.hooksPath) ]] || git config core.hooksPath .githooks # check.py looks at every push

declare -A images=([bazzite]=ghcr.io/ublue-os/bazzite:stable [mint22]=linuxmintd/mint22.3-amd64 [mint27]=linuxmintd/mint27-amd64)
systems=(bazzite mint22 mint27)
if [[ -n ${images[${1:-all}]:-} ]]; then systems=("$1"); shift; fi
situations=("$@")
if ((!$#)); then mapfile -t situations < <(grep -oP '"\K\w+(?=": \(\w+, ")' tests/drive.py); fi
out=${OUT:-$(mktemp -d)}

# On Bazzite in KDE's own window manager on Wayland, on Mint in Xfce's on X11.
inside='
export XDG_RUNTIME_DIR=$(mktemp -d) HIDES=1
if command -v kwin_wayland > /dev/null; then
    export XDG_CURRENT_DESKTOP=KDE KWIN_COMPOSE=Q
    timeout 140 dbus-run-session bash -c "kwin_wayland --virtual --no-lockscreen --width 1280 --height 800 --socket wayland-9 > /tmp/kwin 2>&1 &
        for ((i = 0; i < 200; i++)); do [[ -S \$XDG_RUNTIME_DIR/wayland-9 ]] && break; sleep 0.1; done; sleep 1
        WAYLAND_DISPLAY=wayland-9 GDK_BACKEND=wayland python3 /allset-launcher/tests/drive.py $0"
else
    export XDG_CURRENT_DESKTOP=XFCE DISPLAY=:9
    Xvfb :9 -screen 0 1280x800x24 > /dev/null 2>&1 &
    sleep 1
    timeout 140 dbus-run-session bash -c "xfwm4 --compositor=off > /dev/null 2>&1 & sleep 1; python3 /allset-launcher/tests/drive.py $0"
fi'

for system in "${systems[@]}"; do
    image=${images[$system]}
    if [[ $system == mint* ]]; then # the image has Mint's libraries, but no screen
        docker build -q ${BUILD_OPTIONS:-} -t "allset-launcher-$system" - > /dev/null <<< "FROM $image
            RUN apt-get update; apt-get install -y --no-install-recommends xvfb xfwm4"
        image=allset-launcher-$system
    elif ! docker image inspect "$image" > /dev/null 2>&1; then # first, because every situation has a time limit
        docker pull -q "$image" > /dev/null
    fi
    mkdir -p "$out/$system"
    chmod 777 "$out/$system"
    for situation in "${situations[@]}"; do echo "$system $image $situation"; done
done | xargs -P "${JOBS:-10}" -L 1 bash -c 'set -o pipefail
    result=$(timeout 150 docker run --rm --cap-add SYS_NICE -v "$PWD:/allset-launcher:ro" -v "$1/$2:/out" -e OUT=/out --entrypoint bash "$3" -c "$0" "$4" 2>&1) && failed= || failed=1
    grep -E "^(ok|FAIL) " <<< "$result" | sed "s/^/$2  /" || echo "$2  FAIL $4: no result"
    if [[ $failed ]]; then grep -vE "^(ok|FAIL) |Gtk-WARNING|^$" <<< "$result" | grep -vE "portal|dbus-daemon|pw.conf|Glycin|fuse|xfconf|SpiReg" | tail -15; exit 1; fi' "$inside" "$out"
