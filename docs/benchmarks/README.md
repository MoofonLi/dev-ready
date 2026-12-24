# Tests of dev-ready

Three small tests, with their scripts, results, and limits.

| Test | Result | Main limit |
| --- | --- | --- |
| [Same website, with and without dev-ready](coffee-shop/results/round-1/README.md) | Function 10 of 10 on both sides. Looks 36 against 31 of 40 for dev-ready. AI usage 2.3 times higher with dev-ready. | One site per side; AI judges; dev-ready 1.7.0 |
| [Does the guard step in?](guard/results.md) | Caught 23 of 32 new risky actions and left all 24 harmless ones alone. | Tests the guard script directly, not a live AI |
| [How long does installing take?](install-timing.md) | Plugin 3.6 s, new project 3.0 s (medians of 5). | Without the interview or the first Docker start |
