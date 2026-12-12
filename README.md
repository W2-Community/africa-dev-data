# Africa Dev Data

An open list of crypto and web3 projects built by developers in Africa,
maintained in public by [Hashed Emergent](https://hashedem.com) and the
communities that contribute to it.

It feeds the
[Developer Report by Hashed Emergent](https://devs.hashedem.com), which
measures open-source crypto developer activity in Nigeria, Kenya and South
Africa, with Egypt and Ghana for comparison.

**Why this repository exists.** Anyone can see what is in the list, who
added it, when, and why a submission was accepted or turned down. Nothing
enters the data privately. If you think your community is missing from
the report, add its projects here and the history will show it.

## What belongs here

- **Public GitHub repositories with crypto or web3 code**: smart contracts,
  dApps, wallets, SDKs, protocol and infrastructure code, developer tools.
- **Your own repositories.** A personal repository (`github.com/<you>/<repo>`)
  can only be added by its owner, in a pull request opened by that owner.
- **Any organisation's repositories.** Anyone can add a repository owned by
  an organisation (`github.com/<org>/<repo>`). Communities and ecosystem
  teams are welcome to submit their projects in bulk.

Not accepted: private repositories, forks, empty repositories, projects
with no crypto code, and other people's personal repositories.

## Three ways to submit

Each way ends in **one pull request**, however many repositories you have.

### 1. Let your AI agent do it (fastest)

If you use Claude Code, Codex, Cursor or another coding agent with
terminal access, install the skill:

```bash
npx skills add W2-Community/africa-dev-data
```

Then ask: *"Submit my web3 projects to africa-dev-data."* The agent:

1. finds every public repository you own
2. keeps the ones with crypto code
3. shows you the list to confirm
4. opens the pull request under your name

Using a chat assistant without the skill? Copy the prompt in
[prompts/submit.md](prompts/submit.md) and paste it in.

### 2. Run the scanner yourself

You need [git](https://git-scm.com), [Python 3.9+](https://python.org) and
the [GitHub CLI](https://cli.github.com) (`gh auth login` once).

```bash
gh repo fork W2-Community/africa-dev-data --clone && cd africa-dev-data
python tools/scan.py                     # shows your crypto repositories and a draft
python tools/scan.py --write             # saves the draft to migrations/
# Optional: --community web3bridge (see communities.txt), --include-orgs
```

Open the new file in `migrations/`, delete any line that should not be
there, then:

```bash
git checkout -b add-my-projects
git add migrations && git commit -m "Add my projects"
git push -u origin HEAD && gh pr create --fill
```

### 3. Do it by hand in the browser

[CONTRIBUTING.md](CONTRIBUTING.md) walks through it step by step, with no
tools to install.

Don't use GitHub at all? Use the form at
[devs.hashedem.com/submit](https://devs.hashedem.com/submit) and a
maintainer will add your organisation's repository in a public pull
request. Personal repositories still need their owner's own pull request.

## The format

Each submission is a new file in `migrations/` named
`YYYY-MM-DDThhmmss_<your-name>`, using the current UTC time. For example:
`migrations/2026-12-02T143000_ada`.

```text
-- community: web3bridge
repadd Stellar https://github.com/ada/soroban-escrow #protocol
repadd "BNB Chain" https://github.com/my-startup/wallet-app
repadd Unclassified https://github.com/ada/hackathon-dapp
```

- `-- community: <name>`: optional. Credits your community from
  [communities.txt](communities.txt). If yours is missing, ask in your pull
  request.
- `repadd <ecosystem> <url> [#tags]`: one line per repository and
  ecosystem.
  - The ecosystem name comes from [ecosystems.txt](ecosystems.txt). Put
    names with spaces in quotes.
  - Not sure which ecosystem? Write `Unclassified`. The check suggests one
    from your code, and a maintainer picks it before merging.
- Tags are optional, for example `#protocol`, `#sdk`, `#developer-tool`
  or `#wallet`.
- Lines starting with `--` or `#` are comments.
- One pull request can add up to 500 lines. Split a larger list across
  pull requests.
- Use the repository's current URL. If it was renamed or moved, the check
  tells you the new one.

This is the same format as Electric Capital's
[open-dev-data](https://github.com/electric-capital/open-dev-data), so
accepted repositories can be sent on to that dataset unchanged.

## What happens after you open the pull request

1. **An automatic check runs**:
   - the repositories exist, are public, aren't forks and have commits
   - personal repositories belong to you
   - the ecosystems are known
   - your code shows crypto signals

   Its report is on the pull request's "Checks" tab. If your GitHub
   account is very new, GitHub holds the check until a maintainer starts
   it.
2. **A maintainer reviews it within 7 days** and merges it, or closes it
   with a reason label. The rules are in [POLICY.md](POLICY.md).
3. **The next quarterly release** of the Developer Report reads the
   registry at a fixed commit. From release 2027-Q1, the first to read
   the registry, that commit is recorded in [releases/](releases/).

## How a repository affects the report

Adding a repository **does not add anyone to the numbers by itself**.

- **Only real activity counts.** The report counts developers who made
  commits to it in the quarter. Bots and automated accounts are excluded.
- **Countries come from profiles.** A developer counts for a country only
  if the location on their own GitHub profile places them there.
- **Figures are observed minimums.** Developers whose location can't be
  read aren't counted for any country.
- **People are never named.** The report publishes counts only: no
  developer is named, and only organisation repositories are ever named.

Repositories Electric Capital doesn't track yet are read directly from
GitHub, with two differences from Electric Capital's own counting:

- **Default branch only.** Electric Capital counts commits on every
  branch and tag. For a repository read from the registry, only commits
  on the default branch count, so its figure can be lower.
- **One GitHub account is one developer.** Electric Capital merges a
  person's several accounts into one developer. Registry commits are
  matched by GitHub account, so a developer who appears in both sources
  under the same account is counted once.

Hashed Emergent also sends accepted repositories to Electric Capital's
open-dev-data once a quarter. Electric Capital reviews that pull request
on its own schedule, which can take weeks, so we can't say when a
repository will appear in their dataset.

## What is public about you

The registry lists repositories, never people. But a personal
repository's URL contains its owner's GitHub username, and that URL is
public here and in Electric Capital's dataset once it is sent on. Submit a
personal repository only if you are comfortable with that.

## Removing a repository

Add a new migration file with `reprem <ecosystem> <url>`, or open an issue.
Owners of personal repositories can remove them at any time, and it takes
effect from the next release. If the repository was already sent to
Electric Capital, the next quarterly pull request to them asks for its
removal too; they decide when that happens.

## Questions, appeals and conduct

- **A question or an appeal:** open an
  [issue](../../issues/new/choose).
- **How we behave here:** [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- **A way round the check, or another security problem:** report it
  privately, as [SECURITY.md](SECURITY.md) describes.
- **How the check was tested:** [tests/README.md](tests/README.md).

## Licence

- **Data** (`migrations/`, `ecosystems.txt`, `communities.txt`,
  `releases/`): [CC BY 4.0](LICENSE-CC-BY.md). Credit "Africa Dev Data by
  Hashed Emergent".
- **Code** (`tools/`, `tests/`, `skills/`): [MIT](LICENSE-MIT.md).
- **Ecosystem names**: from Electric Capital's open-dev-data, used under
  CC BY 4.0.

This repository is independent of Electric Capital and not endorsed by it.
