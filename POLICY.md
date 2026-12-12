# Inclusion policy

This is how submissions are judged. It applies to everyone the same way,
including Hashed Emergent's own imports. No one can pay for inclusion, and
no submission is accepted outside a public pull request.

There is one exception, and it is on the record. The first 15 organisation
repositories (16 lines, because one is listed under two ecosystems) came
with this repository's first commit, before pull requests were possible.
They are in `migrations/2026-12-02T071920_hem-import`, with their source
and the rule used at the top of the file. Every import since then is a
pull request labelled `hem-import`, checked like any other.

## Accepted

A repository is accepted when all of these hold:

1. It is public on GitHub, is not a fork, and has commits.
2. It contains crypto or web3 code: smart contracts, a dApp, a wallet,
   an SDK, protocol or infrastructure code, or a developer tool for
   crypto.
3. It is either owned by an organisation, or it is a personal repository
   submitted by its owner.
4. It is listed under an ecosystem from `ecosystems.txt`, or as
   `Unclassified` for a maintainer to classify before merging. No
   `Unclassified` line is merged: if a maintainer can't tell the
   ecosystem, the pull request waits with `needs-classification` until
   the contributor says.

There is no requirement about where the authors live. Whether a
contributor counts for an African country is decided later, from their own
GitHub profile location, the same way for every repository.

## Turned down, and the label used

| Label | Meaning |
|---|---|
| `rejected:not-crypto` | No crypto or web3 code found, and the description doesn't explain one |
| `rejected:not-owner` | A personal repository submitted by someone other than its owner |
| `rejected:fork` | A fork. Submit the original repository instead |
| `rejected:no-activity` | Empty, a placeholder, or created only to be listed |
| `duplicate` | Already in the registry under that ecosystem |

A maintainer closing a pull request always uses one of these labels, and
adds a comment when it isn't obvious.

## Other labels

| Label | Meaning |
|---|---|
| `needs-classification` | Contains `Unclassified` lines. Not merged until each has an ecosystem |
| `accepted` | Merged |
| `hem-import` | A pull request importing repositories from data Hashed Emergent already holds, with the source in the file |

## Review

- **Every pull request is reviewed within 7 days** by a maintainer listed
  in `MAINTAINERS`. Write access to the repository doesn't make someone a
  maintainer; the `MAINTAINERS` file does.
- **Maintainers start held checks.** GitHub holds the check for accounts
  that are very new to GitHub until a maintainer clicks "Approve and run".
  A maintainer does that when first looking at the pull request, after
  reading the changed files.
- **A maintainer never merges their own pull request.** Another
  maintainer reviews and merges it, whether it is a submission or a change
  to the tools.
- **The check must pass before a merge**, for maintainers and
  administrators too.
- **Maintainers may change a line before merging**, for example to set an
  ecosystem or a tag. They don't add repositories to someone else's pull
  request.
- **To appeal a decision**, reopen the pull request or open an
  [appeal issue](../../issues/new?template=appeal.yml) explaining why. A
  different maintainer looks at appeals where possible.

## Removal

- A repository's owner can remove it with a `reprem` line or an issue.
  The removal applies from the next quarterly release.
- An organisation's repository is removed when the organisation asks.
- Hashed Emergent's erasure requests are applied the same way.
- **Electric Capital's dataset is separate.** If the repository was
  already sent on to Electric Capital's open-dev-data, the next quarterly
  pull request to them asks for its removal too. They review it on their
  own schedule, and we can't remove it from their dataset ourselves.

## What the registry never contains

- The registry never contains people's names, emails or profile links.
- It lists only repositories. A personal repository's URL
  (`github.com/<username>/<repo>`) does show its owner's username, in this
  public repository and in Electric Capital's dataset once it is sent on.
  That is why only the owner can add one.
- Hashed Emergent's report never names a person, and names only
  organisation repositories.
