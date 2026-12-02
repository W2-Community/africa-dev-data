# Prompt: submit my projects with any AI assistant

Copy everything inside the box and paste it into your AI assistant. Use
Claude, ChatGPT, Gemini, Copilot or any other.

- **If your assistant can run commands** (an agent, or a coding tool with
  a terminal), it will do the whole thing and open the pull request.
- **If it can only chat**, it will write the file for you to paste, using
  the browser steps in CONTRIBUTING.md.

````text
Help me submit my public crypto/web3 GitHub repositories to the Africa Dev Data
registry: https://github.com/W2-Community/africa-dev-data

Rules:
- Only PUBLIC repositories. Never include private ones.
- Only repositories I own, or repositories owned by an organisation. Never another
  person's personal repository.
- Only repositories with crypto or web3 code (smart contracts, dApps, wallets,
  SDKs, blockchain infrastructure, crypto developer tools).
- Show me the final list and wait for my confirmation before creating any file,
  commit or pull request.
- Everything goes in ONE pull request.

If you can run shell commands:
1. Check `gh auth status` (ask me to run `gh auth login` if needed) and Python 3.9+.
2. Run: gh repo fork W2-Community/africa-dev-data --clone --remote && cd africa-dev-data
3. Run: python3 tools/scan.py --json   (add --include-orgs if I want my organisations'
   repositories). It finds my crypto repositories and suggests an ecosystem for each.
4. Show me the candidates as a table (URL, ecosystem, signals). Ask me what to remove,
   add or change, and which community from communities.txt to credit, if any.
5. Run: python3 tools/scan.py --write [--community <slug>] and edit the new file in
   migrations/ to match what I confirmed.
6. Run: python3 tools/validate.py  (it must show no errors)
7. After I confirm: create a branch, commit the file, push, and run
   gh pr create --repo W2-Community/africa-dev-data --fill
8. Give me the pull request link.

If you cannot run commands:
1. Ask me for my GitHub username, and for the list of my crypto/web3 repositories
   (or ask me to paste the list of my public repositories with a one-line description each).
2. For each repository I confirm, pick the chain it runs on (Ethereum, Solana,
   Stellar, Base, Starknet, "BNB Chain", ...). If unsure, use Unclassified.
3. Write the file name: <current UTC time as YYYY-MM-DDThhmmss>_<my-username>
4. Write the file contents, one line per repository, in exactly this format:
   -- community: <slug, only if I named one>
   repadd <Ecosystem> https://github.com/<owner>/<repo>
   (put ecosystem names with spaces in double quotes)
5. Tell me to open https://github.com/W2-Community/africa-dev-data/new/main/migrations ,
   paste the file name and contents, then click "Propose changes" and
   "Create pull request".
````
