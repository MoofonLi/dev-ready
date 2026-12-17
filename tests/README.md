# tests

| Tier | Scope | Speed |
| --- | --- | --- |
| `unit/` | Single module, no network, no filesystem outside `tmp_path` | fast, run on every commit |
| `integration/` | Real tarball fetch of the manifest-pinned upstream commit | network, run with `-m network` |
| `e2e/` | Full real-network `dev-ready init` generation | network, run with `-m network` |

Conventions: pytest, files named `test_*.py`, no network in unit tests. Network tests are deselected by default and invoked explicitly with `uv run pytest -m network`. The test suite never calls Git from inside `src/dev_ready`.

CI (`.github/workflows/ci.yml`) has three jobs: `test` (offline suite and lint), `vendored-drift` (FR-16 byte equality, Design Reference list, and NOTICES sync), and `generate-and-verify` (a real generation, the stack-facts check, and a start through the generated project's Start Script, which builds, runs `prestart.sh`, starts the stack, and polls its health).

## Adapters to third-party libraries are tested against the real library

Where a module exists to adapt a third-party library to one of our interfaces, **at least one test must drive it through the real library**, not a monkeypatched stand-in. A test that patches the library out and asserts on the arguments we passed can only confirm we passed them; it cannot confirm the library accepts them, and it goes on passing while the adapter is broken for every user. The tarball extractor, for example, is tested against real `tarfile` archives built in `tmp_path`.

Fakes injected at *our own* seams stay correct and preferred. The rule applies only at the outermost boundary, where our arguments cross into code we do not own.
