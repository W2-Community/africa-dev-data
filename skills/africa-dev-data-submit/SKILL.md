---
name: africa-dev-data-submit
description: Submit the user's crypto/web3 GitHub repositories to the Africa Dev Data registry (W2-Community/africa-dev-data) in one pull request. Use when the user asks to submit, add or list their web3, blockchain or crypto projects to Africa Dev Data, the Hashed Emergent developer report, or "africa-dev-data".
---

# Submit projects to Africa Dev Data

You are helping a developer list their public crypto and web3 repositories
in the Africa Dev Data registry. You do this through one pull request,
opened under their own GitHub account. The registry is public, and every
line is reviewed by a maintainer.

## Rules you must follow

- **Public repositories only.** Never list a private repository, and never
  print the contents of one.
- **Only repositories the user may submit:**
  - personal repositories they own
  - repositories of organisations, whoever owns them

  Never add another person's personal repository.
- **Always confirm first.** Show the user the final list and wait for
  their confirmation before you create the file, commit, push or open the
  pull request.
- **Never invent ecosystems.**
  - Use the scanner's suggestion or a name that appears exactly in
    `ecosystems.txt`.
  - Otherwise use `Unclassified`.
- **One pull request** for all of the repositories.

## Steps

1. **Check the tools.**
   - Run `gh auth status`. If they aren't logged in, ask them to run
     `gh auth login`.
   - Check that Python 3.9 or newer is available (`python3 --version`).
2. **Fork and clone:**
   ```bash
   gh repo fork W2-Community/africa-dev-data --clone --remote
   cd africa-dev-data
   git checkout -b add-projects-$(date -u +%Y%m%d)
   ```
   If the fork already exists, `gh repo fork` reuses it. In that case, run
   `git pull upstream main` to bring it up to date first.
3. **Scan:** run `python3 tools/scan.py --json`.
   - Add `--include-orgs` if the user wants their organisations'
     repositories too.
   - It lists every public, non-fork repository the user owns, all pages,
     and keeps those with crypto code.
   - It skips repositories already in the registry and suggests an
     ecosystem for each.
4. **Review with the user.**
   - Present the candidates as a short table: URL, suggested ecosystem and
     the signals found.
   - Ask whether to remove any, whether any crypto repository is missing,
     whether to change any ecosystem, and which community (if any) from
     `communities.txt` to credit.
   - If they name a repository the scanner missed, include it only if it
     is public and either theirs or an organisation's.
5. **Write the file.**
   - Run `python3 tools/scan.py --write` with the chosen
     `--community <slug>`, then edit the generated file in `migrations/`
     to match what the user confirmed.
   - Or write `migrations/<UTC YYYY-MM-DDThhmmss>_<login>` yourself, in
     this format:
     ```text
     -- community: <slug>
     repadd <Ecosystem> https://github.com/<owner>/<repo>
     repadd "<Ecosystem With Spaces>" https://github.com/<owner>/<repo>
     ```
6. **Check offline:** run `python3 tools/validate.py`. It must report no
   errors.
7. **Commit and open the pull request** after a final confirmation:
   ```bash
   git add migrations
   git commit -m "Add <n> projects"
   git push -u origin HEAD
   gh pr create --repo W2-Community/africa-dev-data --fill
   ```
8. **Report back.** Give the user the pull request URL. Tell them a check
   runs automatically (see the Checks tab) and that a maintainer reviews
   within 7 days.

## If something fails

- **A check error says a repository is someone else's personal
  repository:** remove that line. Its owner can submit it.
- **"Has moved":** replace the URL with the new one shown.
- **Unknown ecosystem:** use `Unclassified`.
- **No crypto signal** is only a warning. Keep the line if the user
  confirms it's a crypto project.
