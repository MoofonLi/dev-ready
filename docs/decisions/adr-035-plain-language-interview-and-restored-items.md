# ADR-035: The Generation Skill interviews in plain language, the catalog regains caveman and i-have-adhd and adds graphify

- Status: **Accepted** (2026-12-02, CEO Moofon), from the `grill-with-docs` session of 2026-12-02 that followed Moofon's first end-to-end test of v1.1.0 in Claude Desktop. Targets v1.2.0.
- Amends: ADR-024 (flow choice is no longer presented by quoting `choose_when` verbatim), ADR-032 (`caveman` and `i-have-adhd` return as `--with` items, and the catalog adds `graphify`), and ADR-016/ADR-033 (the Conversation Language is asked, not inferred).
- Binding: ADR-002 (every new item is pinned in `manifest.json`), ADR-008/ADR-009/FR-16 (vendored snapshots stay byte-identical and attributed), ADR-031 (destination safety is unchanged).

## Context

Moofon tested v1.1.0 as a non-engineer. Six things went wrong:

1. The agent started in his language, then drifted back to English. The rule to "match the user's language" was not enough to keep it there.
2. Claude Desktop generated the project inside its own session folder, not on his Desktop. It also renamed "測試devReady" to `dev-ready-test`, because `PROJECT_NAME` must be ASCII. Moving the result afterwards produced `測試devReady/dev-ready-test`. The CLI already accepts any `--dir`, so the skill had conflated the folder with the project name.
3. After he chose a flow, nothing told him how to use it.
4. The optional catalog felt thin. A dependency check also found that `wayfinder` calls `/prototype` and `interview-me` hands off to `idea-refine`, and neither skill is shipped.
5. The flow descriptions were abstract and full of skill ids, so they did not help him choose. ADR-024 and FR-50 had required quoting them verbatim.
6. The interview felt like a technical form, not a conversation.

## Decision

- **The Conversation Language is the first question.** The Generation Skill asks it before anything else and offers English, 繁體中文, 简体中文, Français, or another language. A top-level rule binds every later message to it, including technical explanations. Project Context records it, as before.
- **Project Folder and Project Name are separate.** The folder keeps the user's name in any script and is passed to `--dir` as an absolute path. The skill derives the ASCII Project Name and states it in one sentence without asking. Before it runs `init`, it confirms that it can write to the Project Folder. If it cannot, for example in a sandboxed desktop session, it stops and explains how to grant access. It never generates elsewhere and moves the result afterwards.
- **The interview is plain.**
  - It asks one question at a time, in everyday words, and each question carries a recommended answer.
  - It explains each choice by its consequence ("your site has logins or payments, so I recommend a security check").
  - Skill ids and flags appear only in the final command the user approves.
  - The two React quality items are offered as one question.
- **Flow Selection Criteria become a plain comparison.** The comparison covers who decides the next step, which situations the flow suits, and where its work ends. It names no skill ids and recommends `mattpocock` when the user is unsure. Verbatim `choose_when` quoting is retired. The four-language Flow Guide introductions are rewritten in the same plain register in the same change (ADR-033 sync rule).
- **Handoff teaches the flow.** After generation, the skill gives three to five sentences in the Conversation Language on how to start with the chosen flow, plus a link to that flow's Flow Guide in that language. Generated files stay English.
- **Catalog changes.**
  - `mattpocock` adds `prototype`, and `addyosmani` adds `idea-refine`, because shipped skills call them.
  - `--with` regains `caveman` (concise replies) and `i-have-adhd` (structured, scannable replies). The interview does not frame them as a reply style to choose. It tells the user what each skill does and when it helps, and asks whether to install it. Moofon's reasoning: the plain register, brevity, and structure each suit a different moment, such as being taught, implementing, or thinking a problem through. They do not conflict, and once installed the user switches per situation.
  - `--with` adds `graphify` (a local code map the agent can query). It needs the `graphifyy` CLI. The Generation Skill installs a pinned version only with the user's consent.
- **Rejected.** `headroom` delivers its savings through machine-level wrap mode, which a project file cannot configure, so it stays out entirely. `code-memory` overlaps `graphify`, installs through a piped shell script, and needs MCP configuration that v1.0 removed. A dev-ready-authored "talk style" skill was also rejected, because Project Context plus `caveman` and `i-have-adhd` already cover it.

## Consequences

- The skill's interview, `references/flows.md`, the manifest's flow descriptions, and the Flow Guide introductions in four languages change together, and so do their structure tests.
- `caveman` and `graphify` are now Apache-2.0, not MIT. Vendoring them must carry their `NOTICE` files into `THIRD_PARTY_NOTICES.md`.
- Moofon decided that default telemetry in a third-party tool is not an admission criterion. The "no outbound telemetry by default" standard proposed during the 2026-08-12 `headroom` measurement is not adopted.

## Amendment (2026-12-02, CEO Moofon)

The v1.2 end-to-end check found that Docker Compose (v5.4.0, buildx v0.36.1) cannot build a project whose absolute path contains non-ASCII characters: BuildKit rejects the session key derived from the path. The same project builds and boots from an ASCII path. Moofon decided that the Generation Skill **recommends an ASCII Project Folder name** and says why in one sentence. A user who still wants a name in another script gets it, with one warning before generation that the app will not start from that path until it is moved to or opened through an ASCII path. The CLI still accepts any `--dir`.
