# Security

The registry's trust rests on its automatic check: it decides whether a
pull request may be merged. A way to get round it matters more than
anything else here.

## What to report

- A pull request that passes the check when it shouldn't: for example one
  that adds someone else's personal repository, edits an old submission,
  or changes files outside `migrations/`.
- A way for a pull request to change the rules it is checked against, or
  to run its own code with more than read access.
- Anything in `tools/` or `.github/workflows/` that leaks a token.

## How to report it

Report it privately. Don't open a public issue or pull request.

Use **Report a vulnerability** on this repository's
[Security tab](../../security/advisories/new). Only the repository's administrators see
the report.

We answer within 7 days. Once it is fixed we credit you in the fix,
unless you would prefer we didn't.

## Not a security problem

A repository you think shouldn't be listed, or a decision you disagree
with, is a normal issue: see [POLICY.md](POLICY.md).
