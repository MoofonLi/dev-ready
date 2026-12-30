# Writing `## Project context` in `AGENTS.md`

After `uvx dev-ready==1.10.0 init ...` succeeds, replace the placeholder line under `## Project context` at the bottom of the generated `AGENTS.md` with a concise bullet list drawn from the interview:

```markdown
## Project context

- **What is being built**: <one-sentence summary of the product or service>
- **Target users**: <who the application is for>
- **Sensitive data**: <what accounts, payments, or personal data it handles, or "none beyond standard user login">
- **Engineering Flow**: `<mattpocock|superpowers|addyosmani|pstack>` — <why this flow fits how the developer wants to work>
- **Review setup**: <tool> builds, <tool> reviews
- **Design direction**: <selected `frontend-design` / `design-*` reference, or "none selected">; movement: <calm | some movement | lively>
- **Deployment Route**: <`FastAPI Cloud` | `Docker Compose on a Linux VM` (plus provider if stated) | `unsupported: <platform>` | `undecided`>
- **Production domain**: <public domain or URL, once known; omit until then>
- **Communication**: Converse with the developer in <Conversation Language>, including technical explanations and errors<; optional response-style preference if stated>.
```

With one coding tool, write **Review setup** as `<tool> builds; a fresh session of the same tool reviews fixes`. The `second-review` skill reads this line.

## Hard rules

- **Never write a password, secret key, token, DSN, or credential value** into `AGENTS.md` or anywhere in `## Project context`. Record only non-secret configuration facts (for example, the Deployment Route, public domain, or whether custom superuser email or external SMTP is used, never the password).
- Keep the fixed part of `AGENTS.md` above `## Project context` intact.
