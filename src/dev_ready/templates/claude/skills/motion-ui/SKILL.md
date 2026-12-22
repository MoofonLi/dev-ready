---
name: motion-ui
description: Add tasteful movement to the app from a short list of checked animated-component sources. Use when building or polishing a screen that customers see, when the user asks for animation, text effects, or a livelier look, and when a design needs one memorable moving element.
---

# Movement in the design

Read **Design direction** under `## Project context` in `AGENTS.md` for the level the user chose. Work with the `frontend-design` skill: it decides what the screen should say, and this one supplies the movement.

- **some movement**: small transitions, one effect on a key screen.
- **lively**: one striking effect per key screen, including moving backgrounds.
- **calm**, or no level recorded: add movement only when the user asks for it.

## Rules

1. **Start with what is there.** A CSS transition or an existing component often does the job. Install something only when it does not.
2. **One signature effect per screen.** Everything around it stays still.
3. **Never put animated backgrounds behind forms, tables, or checkout**, and never make a user wait for an animation to read or click.
4. **Respect reduced motion.** Most of these components do not do it themselves:
   - with the `motion` package, wrap the app once in `<MotionConfig reducedMotion="user">` (from `motion/react`);
   - add Tailwind's `motion-reduce:` variants to CSS animations;
   - content must be complete and readable with no animation at all.
5. **WebGL and canvas effects only at the lively level.** Load them lazily, and show a static fallback on phones, under reduced motion, and when WebGL is missing.
6. **Animate `transform` and `opacity`**, not size or position, so phones stay smooth.

## Where to get components

Use only these sources. Do not copy components from other sites.

| Source | Best for | Licence |
|---|---|---|
| `@motion-primitives` | small transitions and text | MIT |
| `@cult-ui` | interactive pieces | MIT |
| `@react-bits` | text effects and backgrounds; choose the `-TS-TW` version | MIT + Commons Clause |

`@react-bits` components may be used in this app, paid or free, but may not be sold or redistributed as components, for example in a template or a component kit. If the user is building one of those, do not use this source.

## How to install one

Run from `frontend/`. It needs Bun; if Bun is missing, ask the user before installing it (`https://bun.sh`).

1. **Find it**: `bunx --bun shadcn@latest search @motion-primitives`.
2. **Preview it**: `bunx --bun shadcn@latest add @motion-primitives/in-view --path src/components/motion --dry-run`. The preview may print a different folder; the real install follows `--path`. Tell the user in one sentence what it adds, including new packages.
3. **Install it**: the same command without `--dry-run`. The file must land in `src/components/motion/`; if anything lands elsewhere, undo it and choose another component.
4. **Read every file it added.** You are responsible for this code from now on. Stop if it loads anything from the network or does something unrelated to its purpose.
5. **Clean it up**: `bunx biome check --write src/components/motion`, then `bunx tsc -p tsconfig.build.json`. Fix the few problems that remain in the file itself. Never silence a checker, and remove any silencing comment that came with it. If it needs more than small edits, delete it and choose another component.
6. **Look at it** during `/verify`: take a screenshot at desktop and at phone width, and check the browser console.

**Never write your own component in that folder.** `src/components/motion/` holds only installed components, because `useEffect` is allowed there and nowhere else in `src/components/`. Your own components, including wrappers around these, go in the usual folders and follow the usual rules.
