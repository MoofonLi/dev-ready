---
name: knip
description: Find and remove leftover frontend code (files nothing imports, exports nothing reads, packages nothing uses) with knip. Use after a feature or refactor that moved or deleted frontend code, during code review, and when /verify reports a knip FAIL.
---

# Find leftover code (knip)

`knip` lists what the React frontend no longer uses: files nothing imports, exports nothing reads, and packages nothing needs. Agents often leave these behind when they move or delete code.

## How to run

From `frontend/`, with local Bun and installed packages (`bun install` once):

```bash
bun run knip
```

`/verify` runs the same check as its `knip` layer whenever Bun and the packages are installed. If Bun is missing, ask the user before installing it (`https://bun.sh`); never install it silently.

## Acting on findings

1. **An unused file or export you left behind**: delete it, then run `bun run knip` again.
2. **An unused package**: remove it with `bun remove <package>` after checking that nothing loads it dynamically.
3. **A finding the user wants to keep** (for example, a component kept for a planned screen): ask first, then add the narrowest entry to `frontend/knip.json` (`ignoreIssues` for one file, or `ignoreDependencies` for one package). Never ignore whole folders to make the report clean.
4. **Never edit generated files** (`src/client/`, `src/routeTree.gen.ts`): regenerate them instead.

The starting `knip.json` ignores the generated API client, the shadcn/ui library in `src/components/ui/`, installed animated components in `src/components/motion/`, and the starter template's unused packages, so a fresh project reports nothing.
