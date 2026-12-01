#!/usr/bin/env bash
# Assemble the GitHub Pages site for a website-only deploy: the Flatpak repository and its
# .flatpakref/.flatpakrepo files from the latest release's site archive, plus the website from
# this checkout. Releases deploy the whole site themselves.
#
# Usage: scripts/website-deploy-site.sh <site dir>
# GITHUB_REPOSITORY names the repository; GH_TOKEN lets gh read releases and workflow runs.
# Writes skip=true to GITHUB_OUTPUT (when set) if a release is being published right now.
set -euo pipefail

site="$1"
archive_name="flatpak-repository.tar"
app_id="io.github.lukasborges.Kondor"
repository="${GITHUB_REPOSITORY:?GITHUB_REPOSITORY must be set}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work="$(mktemp -d "${RUNNER_TEMP:-/tmp}/website-site.XXXXXX")"
trap 'rm -rf "$work"' EXIT

report_skip() {
    echo "::notice::$1"
    [ -z "${GITHUB_OUTPUT:-}" ] || echo "skip=true" >> "$GITHUB_OUTPUT"
}

is_release_running() {
    local runs
    runs="$(gh run list --repo "$repository" --workflow release.yml --json status \
        --jq '[.[] | select(.status != "completed")] | length')"
    [ "$runs" -gt 0 ]
}

latest_tag() {
    gh release view --repo "$repository" --json tagName --jq .tagName
}

download_archive() {
    gh release download "$1" --repo "$repository" --pattern "$archive_name" --dir "$work"
}

keep_flatpak_files() {
    mkdir "$work/old"
    tar -xf "$work/$archive_name" -C "$work/old"
    test -f "$work/old/repo/config" || { echo "::error::$archive_name holds no repo/ directory"; exit 1; }
    rm -rf "$site"
    mkdir -p "$site"
    mv "$work/old/repo" "$work/old/kondor.flatpakrepo" "$work/old/$app_id.flatpakref" "$site/"
}

main() {
    local tag
    if is_release_running; then
        report_skip "A release is being published: its deploy includes this website"
        return 0
    fi
    tag="$(latest_tag)"
    download_archive "$tag" || { echo "::error::$tag has no $archive_name: publish a release first"; exit 1; }
    keep_flatpak_files
    "$here/scripts/website-site.sh" "$site"
    echo "Site built from the Flatpak repository of $tag and the website of $(git -C "$here" rev-parse --short HEAD)"
}

main
