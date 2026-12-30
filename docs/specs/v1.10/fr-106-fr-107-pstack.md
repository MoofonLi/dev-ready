# FR-106 and FR-107 — pstack and recommendations without repeats

Status: Accepted scope (2026-12-30). Moofon requested implementation of the fourth Engineering Flow and recommendation behavior described below. Release is separate.

## Problem Statement

A project owner wants Lauren Tan's complete pstack skill set without assembling it by hand or being offered the same help twice. A user must know which parts depend on a particular coding tool before choosing the flow.

## Solution and user stories

1. As an owner I can select pstack in the interview or with `--flow pstack`. Existing choices and the default remain available and unchanged.
2. As a user I get all upstream pstack skills, playbooks, supporting resources and attribution at one pinned revision, with a clear starting point for setup and work.
3. As a user I hear what pstack already covers in my language before the AI suggests additional helpers. It skips equivalent recommendations, explains distinct benefits of complementary ones and respects explicit requests.
4. As a project owner I retain the stack skills, safeguards, verification, independent review and deployment guidance. Selecting a flow grants no permission to change global settings, send code elsewhere, start paid services or publish changes.
5. As a user of a different coding tool I can tell which capabilities depend on the host and what setup remains. I can find the flow in the guide and update an existing pstack project.

## Implementation decisions

FR-106 uses the manifest, vendoring and Flow Guide conventions. Preserve upstream bytes, licenses and executable modes. Keep host-specific assets with their dependencies, describe which ones require native plugin support and avoid enabling automations during generation. Explain how the playbook router relates to the Flow Chain and Enhancement roles. Document in all supported languages.

FR-107 applies to the Generation Skill interview. Deduplicate by capability, give concrete examples and retain distinct stack-specific checks. Keep explicit CLI choices available. No new required questions.

## Testing decisions

Use the observable CLI, generated tree and guide, interview and update instructions, and vendoring checks. Prove the complete pinned inventory is usable, overlap and complementary cases, a requested extra, defaults and other flows. Run offline tests, lint, network generation, and packaging checks.

## Out of scope

Changing the internal Spec Loop, switching existing projects between flows, automatic external actions, release or version changes.
