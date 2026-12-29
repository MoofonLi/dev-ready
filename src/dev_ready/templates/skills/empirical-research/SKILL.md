---
name: empirical-research
description: Test the one unproven assumption behind a costly choice before building on it, and let the measured result decide. Use when a new service, dependency, or approach rests on a claim nobody has checked here, or when the user asks whether an idea is worth it. Not for routine changes, bug fixes, matters of taste, or facts the documentation settles.
---

# Empirical research

One small, fair comparison before the expensive step. The result may say no.

## 1. Check without code

Read the owner's goals and principles in `docs/requirements.md`, its "Decision evidence", and what the project already has: its skills, dependencies, services, and tests. If one of these settles the question, say so with the evidence and stop. An idea that breaks a promise, or repeats what is already there, needs no experiment.

## 2. Decide whether to test

Test only when all three are true:

- the answer changes a choice that is costly to undo;
- the evidence is missing;
- the difference can be measured safely.

Otherwise do not test. If it matters but cannot be measured safely, say that it is unknown, and keep what exists or let the owner decide. At most one comparison per feature on your own initiative; the usual tests and debugging do not count.

## 3. Compare

1. Write one question, and the result that would make you reject the idea, before you run anything.
2. Try what exists first. If it already passes, the new option need not be built.
3. Give both options the same starting point and the same task. Repeat a measurement that can vary, such as time.
4. Use a test, a sketch, or a throwaway copy. Anything that creates records runs on the Test Site (`python3 .agents/skills/verify/scripts/test_site.py start`) or in the backend tests. Never use real customers, real payments, or the owner's database, and install nothing in the project before the decision.
5. When the flow has its own step for this, such as `prototype`, `research`, or a sketch while brainstorming, use that step's result instead of repeating it.

## 4. Decide

Follow the result, also when it goes against your proposal. Tell the owner in two or three sentences what you compared, what you measured, and what you will do. Name the limit: fewer taps is not proof of fewer mistakes, and one run without a double booking is not proof that none can happen.

Under "Decision evidence" in `docs/requirements.md`, keep at most three lines: `- E1. YYYY-MM-DD, <ids>. <what was compared>. <numbers>. <decision and limit>`. Then remove the throwaway code.
