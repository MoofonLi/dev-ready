# Tests of dev-ready

Eight small tests, with their scripts, results, and limits.

| Test | Result | Main limit |
| --- | --- | --- |
| [A shop owner and a builder, with and without dev-ready](two-agents/results.md) | Works 12 of 12 on both sides. Looks 35 and 35 against 33 and 34 of 40, both judges preferred dev-ready. dev-ready's folder had 7 of 8 things for a growing project, the other 4. The builder's estimated cost at list prices was about four times as high with dev-ready, and it asked the owner more questions. | One try per side; the owner, the judges, and the checker are AIs |
| [Same website, with and without dev-ready](coffee-shop/results/round-1/README.md) | Function 10 of 10 on both sides. Looks 36 against 31 of 40 for dev-ready. AI usage 2.3 times higher with dev-ready. | One site per side; AI judges; dev-ready 1.7.0 |
| [Five changes after launch, with and without dev-ready](after-launch/results.md) | No clear difference. Both sides did 5 of 5 requests and lost no customer data. dev-ready took 1.8 times as long and used 1.9 times as much AI. | One run per side on a small site; dev-ready 1.7.0 with the 1.7.2 guard |
| [One vague prompt, with and without dev-ready](one-prompt/results.md) | Without dev-ready looked better (35 and 36 against 31 and 32 of 40), worked better (8 against 6 of 8), and used a third of the AI. dev-ready had more of what a growing site needs (6 against 2 of 8). | One try per side; AI judges; 1.7.3 before its release |
| [A short brief and three details, with and without dev-ready](three-details/results.md) | **Set aside**: the messages made the AI skip dev-ready's own workflow, so it says little about dev-ready. For the record: works 11 of 12 on both sides. Looks about equal (33 and 34 against 33 and 33 of 40). dev-ready's folder had all 8 things for a growing project, the other 3. dev-ready took 2.7 times as long and 3.5 times as much AI. | One try per side; AI judges; 1.7.3 before its release |
| [Do three skills for the owner's judgement help?](judgement/results.md) | No difference. Version 1.7.5 and an unreleased version with the three skills both followed the owner's written preferences, and both remembered a new rule in the next conversation (3 of 3 each). | One small project; few runs; one model |
| [Does the guard step in?](guard/results.md) | On an exam written by another AI, version 1.7.2 caught 35 of 40 risky actions (1.7.1: 24) and left 39 of 40 harmless ones alone. | Tests the guard script directly, not a live AI |
| [How long does installing take?](install-timing.md) | Plugin 3.6 s, new project 3.0 s (medians of 5). | Without the interview or the first Docker start |
