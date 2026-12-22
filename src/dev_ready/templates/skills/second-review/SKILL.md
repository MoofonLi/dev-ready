---
name: second-review
description: Have finished work checked by a reviewer that did not write it - another coding tool when the user has one, otherwise a fresh sub-agent for the fixes made after code review. Use after code review and /verify on a finished feature or bug fix, and whenever the user runs /second-review.
---

# Second Review

One agent builds and a different one checks. The reviewer reports; it never changes the project. The project owner may not read code, so every finding says what would happen to the app.

## Which part to follow

- The user typed `/second-review`, or you were started as the reviewer → **Reviewing**.
- You built the work and it is finished → **Asking for a review**.

## Asking for a review (the builder)

Do this once per finished piece of work (a feature, a spec, or a bug fix), after the flow's own code review and `/verify`. Not per ticket, and not for work a user cannot observe, such as a rename or a formatting fix.

1. Read **Review setup** under `## Project context` in `AGENTS.md`. When it is missing, treat the project as having one tool.
2. **One tool**: check whether the code review led to fixes that nobody has reviewed since. If not, stop here; no Second Review is needed.
3. Write the request to `.scratch/reviews/<slug>/request.md`. First create `.scratch/reviews/.gitignore` containing `*` if it is absent, so requests and reports stay out of Git. The request says:
   - **Base**: the commit the review starts from (`git rev-parse` output). That is the commit before this work began. With one tool, it is the commit that was already reviewed.
   - **Spec**: the path of the spec, plan, or ticket, or the user's own words when there is none.
   - **What changed**: two or three sentences.
   - **Verification Evidence**: links to the screenshots, and the check results including every `SKIP`.
   - **Built by**: the coding tool you are running in.
4. Hand it over:
   - **Two or more tools**: tell the user in one sentence to open the reviewing tool in this project's folder and type `/second-review`, then come back here when it is done. Do not call the work finished yet; say it is waiting for its review.
   - **One tool**: start a sub-agent with a fresh context. Give it the request's path and the **Reviewing** section, and ask it to review only the fixes. If this tool cannot start sub-agents, say so, and ask the user to open a new session here and type `/second-review`.

## Reviewing (the reviewer)

**Never edit, fix, stage, or commit anything.** The only file you write is the report. If you wrote this code earlier in this same session, stop and say that a different tool or a new session has to review it.

1. **Find the request.** Use the one the user names, otherwise the newest request that has no report. With no request at all, ask what to review and from which commit.
2. **Read before judging**: the request, the spec, `AGENTS.md`, and the whole change: `git diff <base>` plus every file listed by `git ls-files --others --exclude-standard`. Open the surrounding code when a change depends on it.
3. **Look for what would hurt the app**: behaviour the spec asked for that is missing or wrong, cases that break, lost or leaked data, missing permission checks, model changes without a migration, screens that fail on a phone, and complexity the change does not need. `frontend/src/components/motion/` may hold only components installed from a published source; report any hand-written component there. You may run read-only checks and `/verify`.
4. **Prove each finding.** Point to the line and explain the input or step that goes wrong. Drop what you cannot support. No findings is a good result; never invent one.
5. **Write the report** to `.scratch/reviews/<slug>/report.md`:
   - **Reviewed by**: the coding tool you are running in. If it is the tool that built the work, say so.
   - **Verdict**: **Ready** when you would ship the change exactly as it is, otherwise **Fix first**. Passing tests alone never justify **Ready**.
   - **Findings**, most important first. For each: `file:line` and the evidence; what would happen to the app, in everyday words; how important it is (**must fix**, **should fix**, or **note**); and, judged separately, how risky the fix itself is (**low**, **medium**, or **high**).
   - **Not checked**: anything you could not look at, and why.
6. **Tell the user** the verdict and the **must fix** findings in the Conversation Language from `## Project context`. When another tool built the work, ask them to go back to it and say that the review is done.

## After the report (the builder)

1. Read the report. Check each finding against the code before acting: reviewers can be wrong. Fix what is right, and tell the user in one sentence each why you leave the rest.
2. Run `/verify` again when a fix changed something a user can observe.
3. If you fixed anything, ask for a check of the fixes only: write `request-2.md` in the same folder with the last reviewed state as its base and the findings you fixed or rejected. The reviewer answers in `report-2.md`.
4. Stop after two rounds. Put any remaining disagreement to the user in plain words, with what each choice means for the app, and let them decide.
