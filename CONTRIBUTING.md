# Submitting by hand, in the browser

This takes about five minutes and needs only a GitHub account. You don't
need git or any tools.

## 1. List your repositories

Write down the public repositories with crypto or web3 code that you want
to add. Each one goes on its own line, like this:

```text
repadd Stellar https://github.com/your-name/your-repo
```

- **The first word** is always `repadd`.
- **The second** is the ecosystem.
  - Search [ecosystems.txt](ecosystems.txt) for the chain it runs on
    (Ethereum, Solana, Stellar, Base, Starknet...).
  - Put names with spaces in quotes, for example `"BNB Chain"`.
  - Not sure, or not in the list? Write `Unclassified`, and name the
    ecosystem in your pull request if you know it.
- **The third** is the repository's URL.

A personal repository can only be added by its owner. An organisation's
repository can be added by anyone.

- One pull request can add up to 500 lines.
- If a repository was renamed or moved, use its current URL.
- A personal repository's URL shows your GitHub username publicly.

## 2. Create your file

1. Open the [migrations folder](../../tree/main/migrations).
2. Click **Add file**, then **Create new file**.
   - GitHub may say you need to fork the repository: click **Fork this
     repository**.
3. Name the file with the current UTC date and time and your name:
   `2026-12-02T143000_your-name`. That's year-month-day, a capital T, then
   hours, minutes and seconds with no separators, then an underscore.
4. Optionally, make the first line your community, for example
   `-- community: web3bridge`. The list is in
   [communities.txt](communities.txt).
5. Paste your lines underneath.

## 3. Open the pull request

1. Click **Commit changes...**, then **Propose changes**.
2. Click **Create pull request**.
3. In the description, add anything a reviewer should know, such as what
   the projects do.

## 4. Watch the check

A check runs automatically within a minute or two. Open the **Checks** tab
on your pull request to see its report.

If your GitHub account is very new, GitHub holds the check until a
maintainer starts it. You don't need to do anything; it starts when a
maintainer looks at your pull request.

- **Errors** must be fixed. Edit your file in the same pull request: open
  the **Files changed** tab, click the "..." menu on your file and choose
  **Edit file**.
- **Warnings and notes** are for the reviewer. You don't need to do
  anything about them.

A maintainer reviews every pull request within 7 days. See
[POLICY.md](POLICY.md).
