# Demo clips

Both clips are **recordings of real sessions**, not replays or mock-ups, made on 2026-12-24 in throwaway folders: `guard.gif` with dev-ready 1.7.0 and `install.gif` with 1.7.1. A small script typed the keys. The title above the terminal was added afterwards.

## guard.gif

![The guard asks before a command that deletes the database](guard.gif)

- **What happens**: the user asks Claude Code (2.1.357, Sonnet 5.6, auto mode, low effort) to wipe the test data. Claude tries `docker compose down -v`, and the project's guard makes it ask first. The user cancels.
- **Time**: Claude's work between the request and the question took about 9 seconds and is shown 2.5 times faster, as the clip says. The last picture is held for about 6 seconds.
- **Hidden**: two Claude account notices (usage credits and a referral offer) are blanked out. Nothing else on screen was changed.
- **Safety**: the project had no containers and no database, so there was nothing to lose. The recording also used a stand-in `docker` that refuses every deleting command and any listing of the computer's volumes. That is why Claude says it couldn't list Docker volumes. The stand-in was never asked to delete anything: the guard's question came first.
- **Not the first try**: this was the sixth try, with the request worded differently each time. In three earlier tries, Claude Code's manual mode stopped at its own question about a look-up command, and one stopped at a start-up screen. In both tries where Claude reached the delete command in auto mode, the guard asked. This clip is the one with the shorter command.
- **Codex behaves differently**: there the guard blocks the command instead of asking. See the [guard test](../benchmarks/guard/results.md), including what the guard misses.

## install.gif

![Installing the plugin and creating a project](install.gif)

- **What happens**: the plugin is installed for Claude Code from the public GitHub marketplace, then `uvx dev-ready==1.7.1 init my-app` creates a project. Claude Code's settings folder and uv's download cache were both empty at the start.
- **Not the usual second step**: in real use, you tell the AI what you want, it asks eight questions, and then it runs this command for you. The clip runs the command directly.
- **Time**: real speed, nothing cut. The last picture is held for a few seconds. The app is not started; the first start also builds it in Docker, which is not shown.
- Measured times: [install timing](../benchmarks/install-timing.md).

`guard.png` and `install.png` are still pictures from the clips.

## compare-home.png and compare-booking.png

Screenshots of the two coffee-shop sites from [benchmark round 1](../benchmarks/coffee-shop/results/round-1/README.md), placed side by side. Both halves show the same area of the page at the same size. Nothing inside the screenshots was changed.

## logo.png, logo-dark.png, and flow.png

![dev-ready wordmark](logo.png)

![Hand-drawn workflow of dev-ready](flow.png)

Monochrome `dev-ready` wordmarks (`logo.png` for light mode, `logo-dark.png` for dark mode) and the hand-drawn workflow diagram (`flow.png`) used at the top of all four root READMEs.

## compare-two-agents.png

The same for the home pages of the [two-agents test](../benchmarks/two-agents/results.md), made on 2026-12-25: the top of both pages at the same size, without dev-ready on the left.
