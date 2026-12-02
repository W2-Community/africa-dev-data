# Inclusion policy

This is how submissions are judged. It applies to everyone the same way,
including Hashed Emergent's own imports. No one can pay for inclusion, and
no submission is accepted outside a public pull request.

## Accepted

A repository is accepted when all of these hold:

1. It is public on GitHub, is not a fork, and has commits.
2. It contains crypto or web3 code: smart contracts, a dApp, a wallet,
   an SDK, protocol or infrastructure code, or a developer tool for
   crypto.
3. It is either owned by an organisation, or it is a personal repository
   submitted by its owner.
4. It is listed under an ecosystem from `ecosystems.txt`, or as
   `Unclassified` for a maintainer to classify before merging.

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
| `needs-classification` | Contains `Unclassified` lines. A maintainer will set the ecosystem |
| `accepted` | Merged |
| `hem-import` | Imported by Hashed Emergent from data it already holds, with the source in the file |

## Review

- **Every pull request is reviewed within 7 days** by a maintainer listed
  in `MAINTAINERS`.
- **Maintainers may change a line before merging**, for example to set an
  ecosystem or a tag. They don't add repositories to someone else's pull
  request.
- **To appeal a decision**, reopen the pull request or open an issue
  explaining why. A different maintainer looks at appeals where possible.

## Removal

- A repository's owner can remove it with a `reprem` line or an issue.
  The removal applies from the next quarterly release.
- An organisation's repository is removed when the organisation asks.
- Hashed Emergent's erasure requests are applied the same way.

## What the registry never contains

- The registry never contains people's names, emails or profile links.
- It lists only repositories.
- Hashed Emergent's report never names a person, and names only
  organisation repositories.
