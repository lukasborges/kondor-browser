#!/usr/bin/env bash
# Runs the Python tests offscreen, on a private D-Bus session and with temporary XDG folders, then
# stops every process that session started. Tests can wake desktop services (ksecretd,
# xdg-desktop-portal-kde) that outlive a plain `dbus-run-session` and keep the output pipe open,
# so `… | tail` would never return (#222). The bus and the tests also get their own
# XDG_RUNTIME_DIR, so a portal they wake never mounts over the desktop's /run/user/<uid>/doc.
#
#   scripts/run-pytests.sh                     # all of tests/
#   scripts/run-pytests.sh tests/passwords -x
set -uo pipefail

main() {
  local bus address daemon home status
  home="$(mktemp -d)"
  mkdir -m 700 "$home/runtime"
  export XDG_RUNTIME_DIR="$home/runtime"
  bus="$(dbus-daemon --session --fork --print-address --print-pid)" || { remove_home "$home"; exit 1; }
  address="$(sed -n 1p <<<"$bus")"
  daemon="$(sed -n 2p <<<"$bus")"
  run_tests "$address" "$home" "$@"
  status=$?
  stop_bus "$address" "$daemon"
  remove_home "$home"
  exit "$status"
}

run_tests() {
  local address="$1" home="$2"
  shift 2
  DBUS_SESSION_BUS_ADDRESS="$address" QT_QPA_PLATFORM=offscreen \
    XDG_CONFIG_HOME="$home/config" XDG_DATA_HOME="$home/data" XDG_CACHE_HOME="$home/cache" \
    python3 -m pytest "${@:-tests}" </dev/null
}

# Stops the processes attached to this private bus, then the bus itself. Processes on any other
# bus, such as the desktop session's, are never touched.
stop_bus() {
  local pid
  for pid in $(pgrep -u "$(id -u)"); do
    on_bus "$pid" "$1" && kill "$pid" 2>/dev/null
  done
  kill "$2" 2>/dev/null
}

# A document portal woken on the private bus still reads the real document store, so its mount is
# detached before the folder is deleted, and the deletion never crosses into another file system.
remove_home() {
  fusermount3 -uz "$1/runtime/doc" 2>/dev/null
  rm -rf --one-file-system "$1"
}

on_bus() {
  tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -qxF "DBUS_SESSION_BUS_ADDRESS=$2"
}

main "$@"
