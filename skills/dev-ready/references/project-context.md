# Writing `## Project context` in `AGENTS.md`

After `uvx dev-ready==0.13.0 init ...` succeeds, replace the placeholder line under `## Project context` at the bottom of the generated `AGENTS.md` with a concise bullet list drawn from the interview:

```markdown
## Project context

- **What is being built**: <one-sentence summary of the product or service>
- **Target users**: <who the application is for>
- **Sensitive data**: <what accounts, payments, or personal data it handles, or "none beyond standard user login">
- **Engineering Flow**: `<mattpocock|superpowers|addyosmani>` — <why this flow fits how the developer wants to work>
- **Design direction**: <selected `frontend-design` / `design-*` reference, or "none selected">
- **Communication**: Converse with the developer in <language><; optional response-style preference if stated>.
```

## Hard rules

- **Never write a password, secret key, token, DSN, or credential value** into `AGENTS.md` or anywhere in `## Project context`. Record only non-secret configuration facts (for example, whether custom superuser email or external SMTP is used, never the password).
- Keep the fixed part of `AGENTS.md` above `## Project context` intact.
