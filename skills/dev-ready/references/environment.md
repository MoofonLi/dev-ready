# Environment Check and consented installs (Step 2)

Run the Environment Check from this skill's own folder (the folder that holds `SKILL.md`):

```bash
sh scripts/environment_check.sh
```

It prints `key=value` lines, always exits `0`, and never installs or changes anything:

| Key | Values |
|---|---|
| `os` | `macos`, `linux`, `wsl`, or `other` |
| `uv`, `git`, `python3`, `docker`, `docker_compose` | a version, or `missing` |
| `docker_running` | `yes`, `no`, or `missing` |
| `docker_desktop_app` | `installed` or `missing` on macOS; `unknown` elsewhere |
| `host_app` | `claude-desktop`, `claude-code`, `codex`, or `unknown` |

Keep the report: step 11 uses `os` and `host_app` to decide whether to offer the Session Launch.

## Rules

- Handle each gap below in the Conversation Language, one tool at a time, and ask before each install. Install only after an explicit yes.
- When a command needs the user's password (`sudo`), ask the user to run it in their own terminal and say when they are done. Never ask for the password.
- After each fix, run the Environment Check again and continue only from what it reports.
- If the user declines, say in one sentence what will not work, then continue where possible:
  - no `uv`: dev-ready cannot run, so stop here;
  - no `git`: the project is still created, but without commits, skill updates, or `/deploy`;
  - no `python3`: the app's start script, `/verify`, and `/guide` cannot run;
  - no Docker: the project is still created, but the app cannot start.

## `os=other`

dev-ready runs on macOS, Linux, and Windows through WSL. On Windows, ask the user to install WSL (`wsl --install` in PowerShell run as administrator, then restart), open a WSL terminal, and start again there.

## `uv=missing`

`uv` is the small program that runs dev-ready. With consent, run the official installer:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

It installs into `~/.local/bin`. For the rest of this session, run `export PATH="$HOME/.local/bin:$PATH"` before re-running the check.

## `git=missing` or `python3=missing`

- **macOS:** both come with Apple's Command Line Tools. With consent, run `xcode-select --install`. A system window opens: the user clicks **Install**, accepts the licence, and waits until it finishes (often several minutes).
- **Linux and WSL:** use the distribution's package manager, for example `sudo apt-get update && sudo apt-get install -y git python3` on Debian or Ubuntu, or `sudo dnf install -y git python3` on Fedora. The user runs it, because it needs their password.

## `docker_running=no`

- **macOS with `docker_desktop_app=installed`:** with consent, run `open -a Docker`. Docker Desktop takes up to a few minutes to start; re-run the check every 15 seconds for up to 3 minutes. If it asks the user to accept terms or sign in, say that signing in is optional and they can skip it.
- **Linux:** for Docker Desktop, run `systemctl --user start docker-desktop`; for Docker Engine, ask the user to run `sudo systemctl start docker`. If Docker is running but answers "permission denied", ask the user to run `sudo usermod -aG docker $USER`, then log out and back in.
- **WSL:** ask the user to open Docker Desktop on Windows and turn on **Settings → Resources → WSL integration** for this distribution.

## `docker=missing` or `docker_compose=missing`

Docker runs the app, its database, and its mail catcher. Give the official download page for the operating system, and walk through it one step at a time:

- **macOS:** <https://docs.docker.com/desktop/setup/install/mac-install/>. Choose **Apple silicon** when `uname -m` prints `arm64`, otherwise **Intel**. Open the downloaded file, drag Docker into Applications, open it once, and accept its terms.
- **Windows with WSL:** <https://docs.docker.com/desktop/setup/install/windows-install/>, then turn on WSL integration as above.
- **Linux:** Docker Engine with the Compose plugin, from <https://docs.docker.com/engine/install/> (pick the distribution), or Docker Desktop for Linux.

Mention that Docker Desktop is free for personal use, education, and small businesses. Wait until the user says it is done, then run the Environment Check again.
