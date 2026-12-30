# Optional Catalog Items (`--with`)

Each skill item gives the id for the step 4 command, then a bold plain label and the consequence-first sentence to use in the interview. Use the label, never the id, in any message or choice picker. Pass selected ids as a comma-separated list to `--with IDS` (omit `--with` when none are wanted; `all` and `none` are not valid ids).

The Scenario Bundle (Must-Ask 7) maps to the skill items. Recommend by default `react-doctor` (screen health checks), `knip` (finding leftover code), and, except for `pstack`, `caveman` and `i-have-adhd` (the two reply helpers), plus `security-audit` when the app handles logins, payments, or personal data. Add `graphify`, `ast-grep`, or `prek` only when the user asks for a code map, structural code rules, or checks on every commit. Real-browser verification needs no item: every project's built-in `verify` skill drives the Browser Tool. Look and design language (Must-Ask 6) maps to the design items. Any `design-<slug>` automatically adds `frontend-design` through the catalog, so a product look always pairs the brand's design guide with polished frontend design craft; listing `frontend-design` as well is harmless. The same question settles movement: add `motion-ui` for some movement or lively, and leave it out for calm. It also adds `frontend-design`.

### Overlap with the chosen flow

Apply this before the Scenario Bundle. Compare what each helper does, not what it is called:

1. Say in one or two sentences, in the Conversation Language, what the chosen flow already covers.
2. Leave out of the recommendation a helper that would do the same job again. If the user asks why it is missing, say that the flow already has it.
3. For a helper that looks similar but adds something, say in its one line what it adds.
4. A helper the user asks for is always included, also one marked skip. Say once that it repeats something, then follow the answer.

Never ask an extra question about it: all of this belongs to the one Scenario Bundle message. Never drop a built-in check because the flow has a similar skill: the framework guidance, the safety hooks, `/verify`, the Secret Scan, `/second-review`, and `/deploy` stay in every project.

For the other three flows, the default recommendation stays as it is.

For `pstack`, say something like: "This flow already brings plain or short answers on request, summaries of what changed, explanations of how the code works, and tough reviews of the code." Then:

| Item | What `pstack` already has | Verdict | What to say |
|---|---|---|---|
| `caveman` | short, direct replies by default, and `/bro` for plain words | skip | Already covered. |
| `i-have-adhd` | `/ketchup` for what changed and what waits, `/teach` for step-by-step explanations | skip | Already covered. |
| `react-doctor` | general TypeScript advice, but no tool that examines the screens | recommend | An automatic tool finds faults in the screens that a reader misses. |
| `knip` | the principle of deleting what is not needed, but nothing that finds it | recommend | A tool lists the code nothing uses any more, so the agent does not have to guess. |
| `security-audit` | reviews that challenge the code in general | recommend | Only for sensitive data, as in the default: a check made for security, step by step. |
| `frontend-design` | none: it checks how screens match, not how to design them | from the look question | Gives the app a look of its own. |
| `motion-ui` | none | from the look question | Adds small animations from checked sources. |
| `graphify` | `/how` and `/why`, which read the code again each time | only when asked | Keeps a lasting map, which pays off once the code is large. |
| `ast-grep` | `/correct`, which turns repeated mistakes into checks | only when asked | Gives those checks a ready tool that looks at the shape of the code. |
| `prek` | none that runs at each commit | only when asked | Runs the checks by itself before every commit. |

In the list of helpers you did not recommend, leave out the two marked skip.

### skill items

- `security-audit`: **Security check on every code review.** The app handles logins, payments, or personal data, so every code review also runs a security check.
- `react-doctor`: **Automatic screen health check.** The agent can run an automatic health check on the app's screens and fix what it finds. Part of the Scenario Bundle's default recommendation.
- `knip`: **Find leftover code.** The agent finds and removes code the app no longer uses, so the project stays tidy as it changes. It needs Bun on this computer, which setup offers to install. Part of the Scenario Bundle's default recommendation.
- `motion-ui`: **Movement in the design.** The app gets small, tasteful animations from a short list of checked sources, and stays readable for people who turn animations off. Chosen by the movement part of the look question, so never offer it again in the Scenario Bundle. It needs Bun on this computer, which setup offers to install.
- `caveman`: **Brief answers on demand.** The agent answers briefly when switched on, which helps while implementing. The user types `/caveman` to start it and says "normal mode" to stop.
- `i-have-adhd`: **Structured, skimmable answers on demand.** The agent makes answers structured and easy to skim, leading with the next action, when switched on. It helps while learning or thinking a problem through. The user types `/i-have-adhd` to start it and says "normal mode" to stop.
- `graphify`: **Code map for large projects.** The agent keeps a map of the code, so it finds things faster as the project grows. It installs one small extra program (`graphifyy`), so it helps most once a codebase is large.
- `ast-grep`: **Structural code rules.** When a coding mistake keeps coming back, the agent turns it into a rule that checks the shape of the code, so it cannot return. Nothing extra is installed.
- `prek`: **Checks on every commit.** Before each commit, the code style is fixed and the changes are checked for passwords or keys. It installs one small extra program (`prek`) and needs Docker running when committing.

### design items

- `frontend-design`: The app gets a distinctive, polished look instead of a plain standard one. Every `design-*` item below adds it automatically, pairing the brand's design guide with this craft.
- `design-airbnb`: The app follows Airbnb's look, using its design guide as a reference.
- `design-airtable`: The app follows Airtable's look, using its design guide as a reference.
- `design-apple`: The app follows Apple's look, using its design guide as a reference.
- `design-binance`: The app follows Binance's look, using its design guide as a reference.
- `design-bmw`: The app follows Bmw's look, using its design guide as a reference.
- `design-bmw-m`: The app follows BMW M's look, using its design guide as a reference.
- `design-bugatti`: The app follows Bugatti's look, using its design guide as a reference.
- `design-cal`: The app follows Cal's look, using its design guide as a reference.
- `design-claude`: The app follows Claude's look, using its design guide as a reference.
- `design-clay`: The app follows Clay's look, using its design guide as a reference.
- `design-clickhouse`: The app follows ClickHouse's look, using its design guide as a reference.
- `design-cohere`: The app follows Cohere's look, using its design guide as a reference.
- `design-coinbase`: The app follows Coinbase's look, using its design guide as a reference.
- `design-composio`: The app follows Composio's look, using its design guide as a reference.
- `design-cursor`: The app follows Cursor's look, using its design guide as a reference.
- `design-dell-1996`: The app follows Dell (1996)'s look, using its design guide as a reference.
- `design-elevenlabs`: The app follows Elevenlabs's look, using its design guide as a reference.
- `design-expo`: The app follows Expo's look, using its design guide as a reference.
- `design-ferrari`: The app follows Ferrari's look, using its design guide as a reference.
- `design-figma`: The app follows Figma's look, using its design guide as a reference.
- `design-framer`: The app follows Framer's look, using its design guide as a reference.
- `design-hashicorp`: The app follows HashiCorp's look, using its design guide as a reference.
- `design-hp`: The app follows HP's look, using its design guide as a reference.
- `design-ibm`: The app follows IBM's look, using its design guide as a reference.
- `design-intercom`: The app follows Intercom's look, using its design guide as a reference.
- `design-kraken`: The app follows Kraken's look, using its design guide as a reference.
- `design-lamborghini`: The app follows Lamborghini's look, using its design guide as a reference.
- `design-linear`: The app follows Linear's look, using its design guide as a reference.
- `design-lovable`: The app follows Lovable's look, using its design guide as a reference.
- `design-mastercard`: The app follows Mastercard's look, using its design guide as a reference.
- `design-meta`: The app follows Meta's look, using its design guide as a reference.
- `design-minimax`: The app follows Minimax's look, using its design guide as a reference.
- `design-mintlify`: The app follows Mintlify's look, using its design guide as a reference.
- `design-miro`: The app follows Miro's look, using its design guide as a reference.
- `design-mistral`: The app follows Mistral AI's look, using its design guide as a reference.
- `design-mongodb`: The app follows Mongodb's look, using its design guide as a reference.
- `design-nike`: The app follows Nike's look, using its design guide as a reference.
- `design-nintendo-2001`: The app follows Nintendo.com (2001)'s look, using its design guide as a reference.
- `design-notion`: The app follows Notion's look, using its design guide as a reference.
- `design-nvidia`: The app follows NVIDIA's look, using its design guide as a reference.
- `design-ollama`: The app follows Ollama's look, using its design guide as a reference.
- `design-opencode`: The app follows OpenCode AI's look, using its design guide as a reference.
- `design-pinterest`: The app follows Pinterest's look, using its design guide as a reference.
- `design-playstation`: The app follows Playstation's look, using its design guide as a reference.
- `design-posthog`: The app follows Posthog's look, using its design guide as a reference.
- `design-raycast`: The app follows Raycast's look, using its design guide as a reference.
- `design-renault`: The app follows Renault's look, using its design guide as a reference.
- `design-replicate`: The app follows Replicate's look, using its design guide as a reference.
- `design-resend`: The app follows Resend's look, using its design guide as a reference.
- `design-revolut`: The app follows Revolut's look, using its design guide as a reference.
- `design-runwayml`: The app follows RunwayML's look, using its design guide as a reference.
- `design-sanity`: The app follows Sanity's look, using its design guide as a reference.
- `design-sentry`: The app follows Sentry's look, using its design guide as a reference.
- `design-shopify`: The app follows Shopify's look, using its design guide as a reference.
- `design-slack`: The app follows Slack's look, using its design guide as a reference.
- `design-spacex`: The app follows Spacex's look, using its design guide as a reference.
- `design-spotify`: The app follows Spotify's look, using its design guide as a reference.
- `design-starbucks`: The app follows Starbucks's look, using its design guide as a reference.
- `design-stripe`: The app follows Stripe's look, using its design guide as a reference.
- `design-supabase`: The app follows Supabase's look, using its design guide as a reference.
- `design-superhuman`: The app follows Superhuman's look, using its design guide as a reference.
- `design-tesla`: The app follows Tesla's look, using its design guide as a reference.
- `design-theverge`: The app follows The Verge's look, using its design guide as a reference.
- `design-together`: The app follows Together AI's look, using its design guide as a reference.
- `design-uber`: The app follows Uber's look, using its design guide as a reference.
- `design-vercel`: The app follows Vercel's look, using its design guide as a reference.
- `design-vodafone`: The app follows Vodafone's look, using its design guide as a reference.
- `design-voltagent`: The app follows VoltAgent's look, using its design guide as a reference.
- `design-warp`: The app follows Warp's look, using its design guide as a reference.
- `design-webflow`: The app follows Webflow's look, using its design guide as a reference.
- `design-wired`: The app follows Wired's look, using its design guide as a reference.
- `design-wise`: The app follows Wise's look, using its design guide as a reference.
- `design-xai`: The app follows xAI's look, using its design guide as a reference.
- `design-zapier`: The app follows Zapier's look, using its design guide as a reference.

### CLI flags and exit codes

- `uvx dev-ready==1.10.0 init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS]`
- Exit codes: `0` success, `1` unexpected error, `2` invalid arguments, `3` upstream tarball fetch failed, `4` destination collision, `5` verification failed.
