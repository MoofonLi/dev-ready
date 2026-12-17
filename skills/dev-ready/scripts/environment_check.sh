#!/bin/sh
# Environment Check for the dev-ready Generation Skill.
# Prints stable key=value lines about this computer. It always exits 0 and
# never installs, starts, or changes anything.
#
#   os                   macos | linux | wsl | other
#   uv, git, python3     version, or "missing"
#   docker               version, or "missing"
#   docker_running       yes | no | missing
#   docker_compose       version, or "missing"
#   docker_desktop_app   installed | missing | unknown (macOS: /Applications/Docker.app)
#   host_app             claude-desktop | claude-code | codex | unknown

first_version() {
  # The first x.y or x.y.z number in a command's output, or "missing".
  if command -v "$1" >/dev/null 2>&1; then
    found=$("$@" 2>/dev/null | grep -Eo '[0-9]+\.[0-9]+(\.[0-9]+)?' | head -n 1)
    echo "${found:-unknown}"
  else
    echo "missing"
  fi
}

case "$(uname -s 2>/dev/null)" in
  Darwin) os=macos ;;
  Linux)
    if grep -qi microsoft /proc/version 2>/dev/null; then os=wsl; else os=linux; fi
    ;;
  *) os=other ;;
esac
echo "os=$os"

apple_stub() {
  # On macOS without the Command Line Tools, /usr/bin/git and /usr/bin/python3
  # are stubs that open an installer window when run, so never run them.
  [ "$os" = macos ] && [ "$(command -v "$1")" = "/usr/bin/$1" ] &&
    ! xcode-select -p >/dev/null 2>&1
}

echo "uv=$(first_version uv --version)"
for tool in git python3; do
  if apple_stub "$tool"; then
    echo "$tool=missing"
  else
    echo "$tool=$(first_version "$tool" --version)"
  fi
done

docker_version=$(first_version docker --version)
echo "docker=$docker_version"
if [ "$docker_version" = missing ]; then
  echo "docker_running=missing"
  echo "docker_compose=missing"
else
  if docker info >/dev/null 2>&1; then echo "docker_running=yes"; else echo "docker_running=no"; fi
  if docker compose version >/dev/null 2>&1; then
    echo "docker_compose=$(first_version docker compose version)"
  else
    echo "docker_compose=missing"
  fi
fi

if [ "$os" = macos ]; then
  if [ -d /Applications/Docker.app ] || [ -d "$HOME/Applications/Docker.app" ]; then
    echo "docker_desktop_app=installed"
  else
    echo "docker_desktop_app=missing"
  fi
else
  echo "docker_desktop_app=unknown"
fi

if [ "${CLAUDE_CODE_ENTRYPOINT:-}" = "claude-desktop" ]; then
  host=claude-desktop
elif [ -n "${CLAUDECODE:-}" ] || [ -n "${CLAUDE_CODE_ENTRYPOINT:-}" ]; then
  host=claude-code
elif [ -n "${CODEX_SANDBOX:-}" ] || [ -n "${CODEX_THREAD_ID:-}" ]; then
  host=codex
else
  host=unknown
fi
echo "host_app=$host"
exit 0
