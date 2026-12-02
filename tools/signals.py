"""
Recognises crypto code in a repository and suggests an Electric Capital
ecosystem for it. A suggestion only: a maintainer confirms every ecosystem
before a pull request is merged, and "Unclassified" is always allowed.

Signals come from dependency files, marker files, languages and topics.
Adapted from the dashboard's reviewed library allow-list.
"""

from __future__ import annotations

import json
import re

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11: read dependency tables with a small fallback
    tomllib = None


class _TomlError(ValueError):
    pass


def _toml_tables(text: str) -> dict:
    """Minimal fallback: top-level keys of each [table], and array items of `dependencies = [...]`."""
    out, table, in_array = {}, "", None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if in_array is not None:
            out.setdefault(table, {}).setdefault(in_array, []).extend(re.findall(r'["\']([^"\']+)["\']', line))
            if "]" in line:
                in_array = None
            continue
        m = re.match(r"^\[+([^\]]+)\]+$", line)
        if m:
            table = m.group(1).strip()
            continue
        m = re.match(r'^([A-Za-z0-9_.\-"]+)\s*=\s*(.*)$', line)
        if m:
            key, value = m.group(1).strip('"'), m.group(2)
            if value.startswith("[") and "]" not in value:
                in_array = key
                out.setdefault(table, {})[key] = re.findall(r'["\']([^"\']+)["\']', value)
            elif value.startswith("["):
                out.setdefault(table, {})[key] = re.findall(r'["\']([^"\']+)["\']', value)
            else:
                out.setdefault(table, {})[key] = value
    return out


def _load_toml(text: str) -> dict:
    if tomllib:
        return tomllib.loads(text)
    flat = _toml_tables(text)
    nested: dict = {}
    for table, keys in flat.items():
        node = nested
        for part in [p for p in table.split(".") if p]:
            node = node.setdefault(part, {})
        node.update(keys)
    return nested

# label -> (dependencies by manifest kind, marker files, suggested ecosystem or None)
LIBRARIES: dict[str, tuple[dict[str, list[str]], list[str], str | None]] = {
    "Hardhat": ({"npm": ["hardhat"]}, ["hardhat.config.js", "hardhat.config.ts"], "Ethereum"),
    "Foundry": ({}, ["foundry.toml"], "Ethereum"),
    "OpenZeppelin": ({"npm": ["@openzeppelin/"]}, [], "Ethereum"),
    "ethers": ({"npm": ["ethers"], "cargo": ["ethers"]}, [], "Ethereum"),
    "viem": ({"npm": ["viem"]}, [], "Ethereum"),
    "wagmi": ({"npm": ["wagmi", "@wagmi/"]}, [], "Ethereum"),
    "web3.js / web3.py": ({"npm": ["web3"], "pypi": ["web3"]}, [], "Ethereum"),
    "Alloy": ({"cargo": ["alloy", "alloy-primitives", "alloy-sol-types"]}, [], "Ethereum"),
    "go-ethereum": ({"go": ["github.com/ethereum/go-ethereum"]}, [], "Ethereum"),
    "thirdweb": ({"npm": ["thirdweb", "@thirdweb-dev/"]}, [], "Ethereum"),
    "RainbowKit": ({"npm": ["@rainbow-me/rainbowkit"]}, [], "Ethereum"),
    "Coinbase / Base": ({"npm": ["@coinbase/onchainkit", "@base-org/"]}, [], "Base"),
    "Solana": ({"npm": ["@solana/web3.js", "@solana/kit"], "cargo": ["solana-program", "solana-sdk", "pinocchio"]}, [], "Solana"),
    "Anchor": ({"npm": ["@coral-xyz/anchor", "@project-serum/anchor"], "cargo": ["anchor-lang"]}, ["Anchor.toml"], "Solana"),
    "Stellar / Soroban": ({"npm": ["@stellar/stellar-sdk", "stellar-sdk", "@stellar/freighter-api"], "cargo": ["soroban-sdk"], "pypi": ["stellar-sdk"]}, [], "Stellar"),
    "Starknet / Cairo": ({"npm": ["starknet", "get-starknet"]}, ["Scarb.toml"], "Starknet"),
    "Celo": ({"npm": ["@celo/contractkit", "@celo/"]}, [], "Celo"),
    "Cosmos": ({"npm": ["@cosmjs/"], "go": ["github.com/cosmos/cosmos-sdk"], "cargo": ["cosmwasm-std"]}, [], "Cosmos Network"),
    "Sui": ({"npm": ["@mysten/sui", "@mysten/sui.js"]}, [], "Sui"),
    "Move": ({}, ["Move.toml"], None),  # Sui or Aptos: needs a person to decide
    "Aptos": ({"npm": ["@aptos-labs/"]}, [], "Aptos"),
    "Polkadot / Substrate": ({"npm": ["@polkadot/"], "cargo": ["frame-support", "sp-core", "ink"]}, [], None),
    "Hedera": ({"npm": ["@hashgraph/sdk"], "go": ["github.com/hashgraph/hedera-sdk-go/"]}, [], "Hedera"),
    "TON": ({"npm": ["@ton/core", "@ton/ton", "@tonconnect/"]}, [], "TON"),
    "Bitcoin": ({"npm": ["bitcoinjs-lib"], "cargo": ["bitcoin", "bdk", "ldk"], "pypi": ["bitcoinlib", "python-bitcoinlib"]}, [], "Bitcoin"),
    "Lightning": ({"cargo": ["lightning"]}, [], "Lightning"),
    "Chainlink": ({"npm": ["@chainlink/"]}, [], None),
    "The Graph": ({"npm": ["@graphprotocol/"]}, [], "The Graph"),
    "IPFS / Filecoin": ({"npm": ["ipfs-http-client", "@web3-storage/", "@lighthouse-web3/", "kubo-rpc-client", "@filecoin-project/"]}, [], None),
    "Wallet SDKs": ({"npm": ["@privy-io/", "@web3auth/", "@dynamic-labs/", "@reown/", "@walletconnect/"]}, [], None),
    "Zero knowledge": ({"npm": ["snarkjs", "circomlib", "circomlibjs", "@noir-lang/"]}, ["Nargo.toml"], None),
    "XRP": ({"npm": ["xrpl"], "pypi": ["xrpl-py"]}, [], "XRP"),
    "Algorand": ({"npm": ["algosdk"], "pypi": ["py-algorand-sdk"]}, [], "Algorand"),
    "Cardano": ({"npm": ["@meshsdk/core", "lucid-cardano", "@emurgo/cardano-serialization-lib-nodejs"]}, [], "Cardano"),
    "Tron": ({"npm": ["tronweb"]}, [], "Tron"),
    "NEAR": ({"npm": ["near-api-js", "near-sdk-js"], "cargo": ["near-sdk"]}, [], "NEAR"),
}

# Languages that only exist for smart contracts.
LANGUAGES = {"Solidity": "Ethereum", "Vyper": "Ethereum", "Cairo": "Starknet", "Move": None, "Clarity": "Stacks", "FunC": "TON", "Tact": "TON"}

TOPICS = {"ethereum", "solidity", "web3", "blockchain", "crypto", "cryptocurrency", "defi", "nft", "dapp", "smart-contracts", "solana",
          "stellar", "soroban", "starknet", "cairo", "evm", "bitcoin", "lightning", "celo", "base", "polygon", "sui", "aptos", "move",
          "cosmos", "hedera", "ton", "web3js", "ethersjs", "hardhat", "foundry", "wagmi", "viem", "stablecoin", "wallet", "dao", "zk"}

MANIFESTS = {"package.json": "npm", "Cargo.toml": "cargo", "go.mod": "go", "requirements.txt": "pypi", "pyproject.toml": "pypi"}


def dependencies(kind: str, text: str) -> set[str]:
    try:
        if kind == "npm":
            data = json.loads(text)
            return {k for sec in ("dependencies", "devDependencies", "peerDependencies") for k in (data.get(sec) or {})}
        if kind == "cargo":
            data = _load_toml(text)
            names = set()
            for sec in ("dependencies", "dev-dependencies"):
                names |= set(data.get(sec) or {})
            names |= set((data.get("workspace") or {}).get("dependencies") or {})
            return names
        if kind == "go":
            return set(re.findall(r"^\s*(?:require\s+)?([a-z0-9.\-]+\.[a-z]+/[^\s]+)\s+v", text, re.M))
        if kind == "pypi":
            if text.lstrip().startswith("[") or "[project]" in text or "[tool." in text:
                data = _load_toml(text)
                deps = (data.get("project") or {}).get("dependencies") or []
                deps += list(((data.get("tool") or {}).get("poetry") or {}).get("dependencies") or {})
            else:
                deps = text.splitlines()
            return {re.split(r"[\s<>=!~\[;]", d.strip(), maxsplit=1)[0].lower() for d in deps if d.strip() and not d.strip().startswith("#")}
    except (ValueError, AttributeError, TypeError):
        return set()
    return set()


def matches(wanted: str, have: set[str]) -> bool:
    return any(h.startswith(wanted) for h in have) if wanted.endswith("/") else wanted in have


# Topics that name a chain vote for it (weaker than code).
TOPIC_ECOSYSTEMS = {"stellar": "Stellar", "soroban": "Stellar", "solana": "Solana", "anchor": "Solana", "starknet": "Starknet",
                    "cairo": "Starknet", "celo": "Celo", "base": "Base", "sui": "Sui", "aptos": "Aptos", "hedera": "Hedera",
                    "ton": "TON", "bitcoin": "Bitcoin", "lightning": "Lightning", "polygon": "Polygon", "cosmos": "Cosmos Network",
                    "ethereum": "Ethereum", "solidity": "Ethereum", "evm": "Ethereum", "near": "NEAR", "cardano": "Cardano",
                    "algorand": "Algorand", "xrpl": "XRP", "tron": "Tron", "arbitrum": "Arbitrum", "optimism": "Optimism",
                    "lisk": "Lisk", "scroll": "Scroll", "stacks": "Stacks", "internet-computer": "Internet Computer"}


def detect(files: dict[str, str | None], languages: list[str], topics: list[str]) -> dict:
    """files: path -> text, present files only. A key may carry a folder after '#'
    ("package.json#contracts"); only the file name matters. Returns
    {"signals": [...], "ecosystems": [ranked suggestions]}."""
    present = {}
    for key, text in files.items():
        present.setdefault(key.split("#", 1)[0].rsplit("/", 1)[-1], []).append(text or "")
    deps = {kind: set() for kind in ("npm", "cargo", "go", "pypi")}
    for name, kind in MANIFESTS.items():
        for text in present.get(name, []):
            if text:
                deps[kind] |= dependencies(kind, text)
    found, votes = [], {}
    for label, (by_kind, markers, eco) in LIBRARIES.items():
        hit = any(m in present for m in markers) or any(matches(w, deps[k]) for k, ws in by_kind.items() for w in ws)
        if hit:
            found.append(label)
            if eco:
                votes[eco] = votes.get(eco, 0) + 2
    for lang in languages:
        if lang in LANGUAGES:
            found.append(f"{lang} code")
            if LANGUAGES[lang]:
                votes[LANGUAGES[lang]] = votes.get(LANGUAGES[lang], 0) + 1
    topical = sorted(set(t.lower() for t in topics) & (TOPICS | set(TOPIC_ECOSYSTEMS)))
    if topical:
        found.append("topics: " + ", ".join(topical))
        for t in topical:
            if t in TOPIC_ECOSYSTEMS:
                votes[TOPIC_ECOSYSTEMS[t]] = votes.get(TOPIC_ECOSYSTEMS[t], 0) + 1
    # EVM tooling is used on many chains; a specific chain beats the generic Ethereum vote.
    specific = {e: v for e, v in votes.items() if e != "Ethereum"}
    ranked = sorted(specific, key=lambda e: -specific[e]) + (["Ethereum"] if "Ethereum" in votes else [])
    return {"signals": found, "ecosystems": ranked}


def has_dependency_signal(found_signals: list[str]) -> bool:
    """True when a library or marker file was found (not only a language or topic)."""
    return any(s in LIBRARIES for s in found_signals)
