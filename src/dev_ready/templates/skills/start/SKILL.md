---
name: start
description: Start this app with Docker Compose and prove it answers at http://localhost:8000. Checks Docker (opening Docker Desktop on macOS), names whatever already holds a needed port, runs the database setup, brings the stack up, checks its health, and opens the browser. Use for the first start, whenever the user asks to start or open the site, whenever the stack is down, and before /verify live checks.
---

# Start

Start the app and prove it answers. The project owner may not read code: they need a site that opens, or a plain explanation of what stands in the way.

## When to run

- The first start after the project was generated.
- Whenever the user asks to start, run, or open the site.
- Whenever the app is down, for example when `/verify` reports `live_health` as `SKIP`, before checking the running app.

## 1. Run the script

From the project root:

```bash
python3 .agents/skills/start/scripts/start_app.py
```

It prints one `PASS`, `FAIL`, or `ACTION` line per step (Docker, services, ports, repair, build, prestart, up, health, browser), then the app URL, the Mailpit URL, and the email to log in with. It never prints the password; say it is `FIRST_SUPERUSER_PASSWORD` in `.env`. Add `--no-browser` when the user does not want a browser window.

| Exit code | Meaning | What to do |
|---|---|---|
| `0` | The app answers at `http://localhost:8000` and Mailpit at `http://localhost:8025` | Tell the user the site is open, and how to log in |
| `1` | A step failed | Relay the `FAIL` line in plain words, fix what it names, and run the script again |
| `3` | Another program holds a port this app needs; nothing was changed | Follow section 2 |
| `4` | Docker is missing or not running | Relay the `FAIL` line; on macOS the script already tried to open Docker Desktop |

## 2. A port is taken

The script reads the ports from the project's Compose configuration and names each holder.

- **Another Docker Compose project**, often another dev-ready project: tell the user which project holds which port and ask whether to stop it. Stopping keeps its data, and it can be started again later. Only after the user agrees, run the script again with `--stop-conflicting <project name>`, once per project. It runs `docker compose -p <project name> stop`.
- **A program outside Docker** (for example a local PostgreSQL): name the program and ask the user to quit it, then run the script again. Never stop, kill, or signal it yourself.
- Never edit `compose.yml` or `compose.override.yml`, never change the app's ports, and never run `docker compose down -v`: it deletes the database.

## 3. Live reload while developing

The script starts the stack in the background. For live reload while you change code, run `docker compose watch` from the project root. It rebuilds on frontend changes and syncs backend code. Run it as a background process if your tool supports one; otherwise tell the user to run it in their own terminal and keep that window open. Stop it before running the start script again.

## 4. What the user sees

Right after generation, the site is still the starting template: a login page and a sample items list. Say so in one sentence, and say that it becomes their app as they build it with the agent.
