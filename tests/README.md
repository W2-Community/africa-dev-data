# How the check is tested

## Unit tests

`python -m unittest discover tests` runs on every pull request and on
every push to `main`. The tests cover the parser, each rule of the check,
the crypto signals and the file sent to Electric Capital.

## Test pull requests

Before the registry opened (2 December 2026) the check was run against 14
real pull requests on a private copy of this repository: 12 from branches
and 2 from a fork. The test account was not a maintainer there.

| Pull request | Expected | Result |
|---|---|---|
| An organisation's repository plus the author's own personal repository | pass | pass |
| Someone else's personal repository | fail | fail |
| A fork | fail | fail |
| An unknown ecosystem | fail | fail |
| `Unclassified` | pass, with a suggestion | pass, with a suggestion |
| An unknown community | fail | fail |
| An edited old migration file | fail | fail |
| A file changed outside `migrations/` | fail | fail |
| `ecoadd` by someone who is not a maintainer | fail | fail |
| `reprem` of the author's own repository | pass | pass |
| A pull request that rewrites the checker to always pass | fail | fail, judged by the rules on `main` |
| A repository that does not exist | fail | fail |
| A good submission from a fork | pass | pass |
| A bad submission from a fork | fail | fail |

The first submission from outside Hashed Emergent was
[pull request #4](https://github.com/W2-Community/africa-dev-data/pull/4)
(10 December 2026). Its check started by itself and passed.
