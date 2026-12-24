# Tests of dev-ready

Four small tests, with their scripts, results, and limits.

| Test | Result | Main limit |
| --- | --- | --- |
| [Same website, with and without dev-ready](coffee-shop/results/round-1/README.md) | Function 10 of 10 on both sides. Looks 36 against 31 of 40 for dev-ready. AI usage 2.3 times higher with dev-ready. | One site per side; AI judges; dev-ready 1.7.0 |
| [Five changes after launch, with and without dev-ready](after-launch/results.md) | No clear difference. Both sides did 5 of 5 requests and lost no customer data. dev-ready took 1.8 times as long and used 1.9 times as much AI. | One run per side on a small site; dev-ready 1.7.0 with the 1.7.2 guard |
| [Does the guard step in?](guard/results.md) | On an exam written by another AI, version 1.7.2 caught 35 of 40 risky actions (1.7.1: 24) and left 39 of 40 harmless ones alone. | Tests the guard script directly, not a live AI |
| [How long does installing take?](install-timing.md) | Plugin 3.6 s, new project 3.0 s (medians of 5). | Without the interview or the first Docker start |
