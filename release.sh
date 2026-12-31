#!/usr/bin/env bash
# Publishes the next alpha from the commit that is checked out, or makes an alpha stable. The workflow "Release" runs it.
#   release.sh            the next number, such as 12-alpha
#   release.sh 12-alpha   12, with the code of 12-alpha
set -euo pipefail
cd "$(dirname "$0")"

numbers() { git tag -l | grep -oE '^[0-9]+'"$1"'$' | grep -oE '^[0-9]+' | sort -n | tail -1; }

out=$(mktemp -d)
if [[ ${1:-} ]]; then
    [[ $1 =~ ^[0-9]+-alpha$ ]] && git rev-parse -q --verify "refs/tags/$1" > /dev/null || { echo "There is no alpha called “$1”." >&2; exit 1; }
    version=${1%-alpha} commit=$(git rev-parse "$1^{commit}")
    ! git rev-parse -q --verify "refs/tags/$version" > /dev/null || { echo "$version is out already." >&2; exit 1; }
    before=$(numbers '') || true
    flags=(--latest="$( ((version > ${before:-0})) && echo true || echo false)" --notes "The same as $1, now as a stable version.")
else
    commit=$(git rev-parse HEAD)
    if git tag --points-at HEAD | grep -E '^[0-9]+-alpha$'; then echo "This commit is out already."; exit; fi
    before=$(numbers -alpha) || true
    version=$((${before:-0} + 1))-alpha
    flags=(--prerelease --generate-notes)
    [[ ! ${before:-} ]] || flags+=(--notes-start-tag "$before-alpha")
fi
git show "$commit:allset-launcher" | sed "s/^VERSION = \"dev\".*/VERSION = \"$version\"/" > "$out/allset-launcher"
[[ $(python3 "$out/allset-launcher" --version) == "$version" ]]
${GH:-gh} release create "$version" "$out/allset-launcher" --target "$commit" --title "$version" "${flags[@]}"
