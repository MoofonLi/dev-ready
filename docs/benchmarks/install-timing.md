# How long does installing take?

Five runs in a row on 2026-12-24 with dev-ready 1.7.1.

| Step | Median | Range |
| --- | --- | --- |
| **Install the plugin for Claude Code** (both commands) | **3.6 s** | 3.2 to 3.6 s |
| **Create the project files**, nothing downloaded before | **3.0 s** | 2.8 to 4.4 s |
| Create the files of another project | 0.9 s | 0.9 to 1.7 s |

This is the time for the commands alone. **A running app takes longer**: see "Not included".

## Every run, in seconds

| Run | `marketplace add` | `plugin install` | Plugin total | First project | Another project |
| --- | --- | --- | --- | --- | --- |
| 1 | 3.11 | 0.50 | 3.61 | 3.22 | 0.87 |
| 2 | 3.04 | 0.57 | 3.62 | 4.35 | 0.91 |
| 3 | 2.65 | 0.53 | 3.17 | 3.01 | 0.88 |
| 4 | 2.85 | 0.53 | 3.38 | 2.82 | 0.88 |
| 5 | 3.07 | 0.56 | 3.64 | 2.96 | 1.65 |

Totals and medians use the exact times, so the last digit can differ.

## Conditions

- **Computer**: Apple M5, 16 GB memory, macOS 26.5. It was busy with other work.
- **Network**: Wi-Fi. Its speed was about 156 Mbps down and 21 Mbps up earlier the same day; it was not measured again.
- **Versions**: dev-ready 1.7.1, Claude Code 2.1.357, uv 0.12.5.
- Each run began with an empty Claude Code settings folder and, for the first project, an empty uv download cache. **Python 3.12 or newer was already installed**; without it, uv downloads that too.

## Not included

- The interview: dev-ready asks you eight questions before it creates a project.
- The first start of the app, which downloads and builds everything in Docker. It was not measured here.
- Installing Claude Code, uv, Python, Docker, or Git, and signing in.
- Typing the commands.

Measure it yourself with `python3 docs/benchmarks/install_timing.py`.
