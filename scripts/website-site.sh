#!/usr/bin/env bash
# Copy the project website into a GitHub Pages site directory, next to the Flatpak repository.
# Used by scripts/flatpak-site.sh (releases) and scripts/website-deploy-site.sh (website changes).
#
# Usage: scripts/website-site.sh <site dir>
set -euo pipefail

site="$1"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

mkdir -p "$site"
cp -a "$here/website/." "$site/"
cp "$here/packaging/kondor.svg" "$here/assets/screenshot.png" "$here/assets/screenshot-dark-sidebar.png" "$site/"
