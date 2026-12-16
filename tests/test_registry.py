"""Parser, validator and signal tests. Run: python -m unittest discover tests"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import registry  # noqa: E402
import signals  # noqa: E402
import validate  # noqa: E402


def facts(owner, name, owner_type="Organization", **kw):
    base = {"nameWithOwner": f"{owner}/{name}", "url": f"https://github.com/{owner}/{name}", "private": False, "fork": False,
            "archived": False, "createdAt": "2024-01-01T00:00:00Z", "ownerType": owner_type, "ownerLogin": owner,
            "commits": 120, "description": "", "signals": ["Hardhat"], "suggested": ["Ethereum"]}
    base.update(kw)
    return base


class Repo:
    """A base and a head checkout in a temporary directory."""

    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base, self.head = self.tmp / "base", self.tmp / "head"
        for d in (self.base, self.head):
            (d / "migrations").mkdir(parents=True)
            (d / "ecosystems.txt").write_text("# header\nEthereum\nStellar\nBNB Chain\n")
            (d / "communities.txt").write_text("web3bridge\nweb3africa\n")
            (d / "MAINTAINERS").write_text("maintainer-one\n")
        self.add("2026-12-01T000000_seed", "repadd Stellar https://github.com/org-a/contracts #protocol\n", both=True)

    def add(self, name, text, both=False):
        for d in ((self.base, self.head) if both else (self.head,)):
            (d / "migrations" / name).write_text(text)
        return f"A\tmigrations/{name}"

    def run(self, diff, author, lookup=None):
        report = validate.Report()
        with mock.patch.dict(sys.modules, {"github": mock.Mock(lookup=lambda pairs: lookup or {})}):
            validate.check_pr(self.base, self.head, validate.parse_diff(diff), author, lookup is None, report)
        return report

    def close(self):
        shutil.rmtree(self.tmp)


class ParserTests(unittest.TestCase):
    def test_split_quotes_like_ec(self):
        self.assertEqual(registry.split(' "BNB Chain" https://github.com/a/b #sdk'), ["BNB Chain", "https://github.com/a/b", "#sdk"])
        with self.assertRaises(registry.ParseError):
            registry.split(' "BNB Chain https://github.com/a/b')

    def test_normalise_url(self):
        self.assertEqual(registry.normalise_url("http://www.github.com/Org/Repo.git/")[0], "https://github.com/Org/Repo")
        for bad in ("https://github.com/someone", "https://gitlab.com/a/b", "https://github.com/a/b/tree/main"):
            with self.assertRaises(registry.ParseError):
                registry.normalise_url(bad)

    def test_file_with_community_and_comments(self):
        r = Repo()
        try:
            r.add("2026-12-02T100000_alice", "-- community: web3bridge\n# a comment\n-- another\nrepadd \"BNB Chain\" https://github.com/org-b/app #defi\n")
            mig = registry.parse_file(r.head / "migrations" / "2026-12-02T100000_alice")
            self.assertEqual(mig.errors, [])
            self.assertEqual(mig.community, "web3bridge")
            self.assertEqual(mig.commands[0].args, ["BNB Chain", "https://github.com/org-b/app"])
            self.assertEqual(mig.commands[0].tags, ["#defi"])
        finally:
            r.close()

    def test_bad_lines(self):
        r = Repo()
        try:
            r.add("Bad Name", "repadd Ethereum\nfoobar x\nrepadd Ethereum https://github.com/a/b BadTag\n")
            mig = registry.parse_file(r.head / "migrations" / "Bad Name")
            text = " ".join(mig.errors)
            self.assertIn("file name", text)
            self.assertIn("needs an ecosystem and a repository URL", text)
            self.assertIn("unknown command", text)
            self.assertIn("tags look like", text)
        finally:
            r.close()

    def test_state_duplicates_and_removal(self):
        r = Repo()
        try:
            r.add("2026-12-02T100000_a", "repadd Stellar https://github.com/ORG-A/contracts\n", both=True)
            r.add("2026-12-03T100000_b", "reprem Stellar https://github.com/org-a/contracts\nreprem Stellar https://github.com/org-a/missing\n", both=True)
            state, _, problems = registry.load_state(r.base / "migrations")
            self.assertTrue(any("already in Stellar" in p for p in problems))
            self.assertTrue(any("cannot be removed" in p for p in problems))
            self.assertEqual(state.pairs, {})
        finally:
            r.close()


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.r = Repo()

    def tearDown(self):
        self.r.close()

    def test_good_org_repo_passes(self):
        d = self.r.add("2026-12-02T100000_alice", "repadd Ethereum https://github.com/org-b/app\n")
        rep = self.r.run(d, "alice", {"org-b/app": facts("org-b", "app")})
        self.assertEqual(rep.errors, [])
        self.assertEqual(len(rep.accepted), 1)

    def test_own_personal_repo_passes_others_fail(self):
        d = self.r.add("2026-12-02T100000_alice", "repadd Ethereum https://github.com/alice/mine\nrepadd Ethereum https://github.com/bob/his\n")
        rep = self.r.run(d, "Alice", {"alice/mine": facts("alice", "mine", "User"), "bob/his": facts("bob", "his", "User")})
        self.assertEqual(len(rep.errors), 1)
        self.assertIn("owned by bob", rep.errors[0])

    def test_maintainer_cannot_add_someone_elses_personal_repo(self):
        d = self.r.add("2026-12-02T100000_m", "repadd Ethereum https://github.com/bob/his\n")
        rep = self.r.run(d, "maintainer-one", {"bob/his": facts("bob", "his", "User")})
        self.assertEqual(len(rep.errors), 1)
        self.assertIn("owned by bob", rep.errors[0])

    def test_maintainer_may_remove_personal_repo(self):
        self.r.add("2026-12-02T090000_bob", "repadd Ethereum https://github.com/bob/his\n", both=True)
        d = self.r.add("2026-12-02T100000_m", "reprem Ethereum https://github.com/bob/his\n")
        rep = self.r.run(d, "maintainer-one", {"bob/his": facts("bob", "his", "User")})
        self.assertEqual(rep.errors, [])

    def test_fork_private_missing_empty_moved(self):
        d = self.r.add("2026-12-02T100000_a", "\n".join(f"repadd Ethereum https://github.com/org/{n}" for n in ("fork", "gone", "empty", "old")) + "\n")
        rep = self.r.run(d, "a", {"org/fork": facts("org", "fork", fork=True), "org/gone": None,
                                  "org/empty": facts("org", "empty", commits=0), "org/old": facts("org", "new-name")})
        text = " ".join(rep.errors)
        for s in ("is a fork", "not found, or is private", "no commits", "has moved"):
            self.assertIn(s, text)

    def test_unknown_ecosystem_and_unclassified(self):
        d = self.r.add("2026-12-02T100000_a", "repadd Narnia https://github.com/org/x\nrepadd Unclassified https://github.com/org/y\n")
        rep = self.r.run(d, "a", {"org/x": facts("org", "x"), "org/y": facts("org", "y", suggested=["Stellar"])})
        self.assertTrue(any("unknown ecosystem 'Narnia'" in e for e in rep.errors))
        self.assertTrue(any("suggests: Stellar" in n for n in rep.notes))

    def test_unknown_community(self):
        d = self.r.add("2026-12-02T100000_a", "-- community: nobody\nrepadd Ethereum https://github.com/org/x\n")
        rep = self.r.run(d, "a", {"org/x": facts("org", "x")})
        self.assertTrue(any("unknown community" in e for e in rep.errors))

    def test_duplicate_of_main(self):
        d = self.r.add("2026-12-02T100000_a", "repadd Stellar https://github.com/org-a/contracts\n")
        rep = self.r.run(d, "a", {"org-a/contracts": facts("org-a", "contracts")})
        self.assertTrue(any("already in Stellar" in e for e in rep.errors))

    def test_files_outside_migrations_and_history(self):
        rep = self.r.run("M\tREADME.md\nM\tmigrations/2026-12-01T000000_seed", "a")
        self.assertEqual(len(rep.errors), 2)
        rep = self.r.run("M\tREADME.md", "maintainer-one")
        self.assertEqual(rep.errors, [])

    def test_maintainer_keywords(self):
        d = self.r.add("2026-12-02T100000_a", 'ecoadd "Lagos Chain"\n')
        self.assertTrue(any("for maintainers" in e for e in self.r.run(d, "a").errors))
        self.assertEqual(self.r.run(d, "maintainer-one").errors, [])

    def test_removal_rules(self):
        d = self.r.add("2026-12-02T100000_b", "reprem Stellar https://github.com/org-a/contracts\n")
        rep = self.r.run(d, "b", {"org-a/contracts": facts("org-a", "contracts")})
        self.assertEqual(rep.errors, [])
        self.assertTrue(any("confirm with the organisation" in w for w in rep.warnings))

    def test_warnings_do_not_fail(self):
        d = self.r.add("2026-12-02T100000_a", "repadd Ethereum https://github.com/org/x\n")
        rep = self.r.run(d, "a", {"org/x": facts("org", "x", commits=2, signals=[], archived=True)})
        self.assertEqual(rep.errors, [])
        self.assertEqual(len(rep.warnings), 3)


class EcosystemRenameTests(unittest.TestCase):
    """Electric Capital renames Stellar, which the seed file uses, to "Stellar Network"."""

    MOVE = 'reprem Stellar https://github.com/org-a/contracts\nrepadd "Stellar Network" https://github.com/org-a/contracts #protocol\n'

    def setUp(self):
        self.r = Repo()

    def tearDown(self):
        self.r.close()

    def rename(self, d):
        (d / "ecosystems.txt").write_text("# header\nEthereum\nStellar Network\nBNB Chain\n")

    def whole(self, d):
        rep = validate.Report()
        validate.check_whole(d, rep)
        return rep.errors

    def test_old_files_stay_valid_once_moved(self):
        self.rename(self.r.base)
        self.assertTrue(any("listed under 'Stellar'" in e for e in self.whole(self.r.base)))
        self.r.add("2026-12-02T100000_move", self.MOVE, both=True)
        self.assertEqual(self.whole(self.r.base), [])

    def test_refresh_and_move_in_one_pull_request(self):
        self.rename(self.r.head)
        d = self.r.add("2026-12-02T100000_move", self.MOVE)
        self.assertEqual(self.r.run(d + "\nM\tecosystems.txt", "maintainer-one").errors, [])

    def test_refresh_without_the_move_is_refused(self):
        self.rename(self.r.head)
        errors = self.r.run("M\tecosystems.txt", "maintainer-one").errors
        self.assertEqual(len(errors), 1)
        self.assertIn("new ecosystems.txt drops", errors[0])

    def test_owner_can_remove_under_a_renamed_name(self):
        self.rename(self.r.base)
        d = self.r.add("2026-12-02T100000_b", "reprem Stellar https://github.com/org-a/contracts\n")
        self.assertEqual(self.r.run(d, "b", {"org-a/contracts": facts("org-a", "contracts")}).errors, [])

    def test_only_a_maintainers_list_counts(self):
        self.rename(self.r.head)
        d = self.r.add("2026-12-02T100000_a", 'repadd "Stellar Network" https://github.com/org/x\n')
        text = " ".join(self.r.run(d + "\nM\tecosystems.txt", "a").errors)
        self.assertIn("only maintainers", text)
        self.assertIn("unknown ecosystem 'Stellar Network'", text)


class SignalTests(unittest.TestCase):
    def test_stellar_beats_generic_evm(self):
        found = signals.detect({"package.json": '{"dependencies": {"@stellar/stellar-sdk": "1", "ethers": "6"}}'}, [], [])
        self.assertEqual(found["ecosystems"][0], "Stellar")
        self.assertIn("Ethereum", found["ecosystems"])

    def test_cargo_and_markers(self):
        found = signals.detect({"Cargo.toml": '[dependencies]\nanchor-lang = "0.30"\n', "Anchor.toml": "x"}, [], [])
        self.assertEqual(found["ecosystems"], ["Solana"])

    def test_solidity_language_and_topics(self):
        found = signals.detect({}, ["Solidity", "TypeScript"], ["defi", "react"])
        self.assertEqual(found["ecosystems"], ["Ethereum"])
        self.assertIn("topics: defi", found["signals"])

    def test_plain_web2_repo_has_no_signal(self):
        found = signals.detect({"package.json": '{"dependencies": {"react": "18"}}'}, ["TypeScript"], ["react"])
        self.assertEqual(found["signals"], [])

    def test_subfolder_manifest_and_topic_vote(self):
        found = signals.detect({"Cargo.toml#contracts": '[dependencies]\nsoroban-sdk = "22"\n'}, [], [])
        self.assertEqual(found["ecosystems"], ["Stellar"])
        self.assertTrue(signals.has_dependency_signal(found["signals"]))
        found = signals.detect({}, ["Solidity"], ["soroban"])
        self.assertEqual(found["ecosystems"], ["Stellar", "Ethereum"])
        self.assertFalse(signals.has_dependency_signal(found["signals"]))

    def test_bad_manifest_is_ignored(self):
        self.assertEqual(signals.detect({"package.json": "{not json"}, [], [])["signals"], [])


class UpstreamTest(unittest.TestCase):
    def test_sends_only_classified_repos_ec_lacks(self):
        import subprocess
        tmp = Path(tempfile.mkdtemp())
        try:
            ec = tmp / "ec.txt"
            ec.write_text("https://github.com/Commitlabs-Org/Commitlabs-Frontend\n")
            out = subprocess.run([sys.executable, str(registry.ROOT / "tools" / "upstream.py"), "--ec-repos", str(ec)],
                                 capture_output=True, text=True, check=True).stdout
            self.assertNotIn("Commitlabs-Frontend", out)
            self.assertIn("repadd Stellar https://github.com/StellarLend/stellarlend-contracts", out)
            self.assertNotIn("Unclassified", out)
        finally:
            shutil.rmtree(tmp)


class UpstreamRemovalTest(unittest.TestCase):
    """A removal here reaches Electric Capital, but only for what this registry sent."""

    def setUp(self):
        sys.path.insert(0, str(registry.ROOT / "tools"))
        import upstream
        self.upstream = upstream
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def row(self, eco, url, tags=()):
        return {"ecosystem": eco, "url": url, "tags": list(tags)}

    def record(self, name, text):
        (self.tmp / name).write_text(text)
        return self.upstream.sent_before(self.tmp)

    def test_nothing_sent_before(self):
        adds, rems = self.upstream.build([self.row("Stellar", "https://github.com/org/a", ["#sdk"])], set(), self.upstream.sent_before(self.tmp / "none"))
        self.assertEqual(adds, ["repadd Stellar https://github.com/org/a #sdk"])
        self.assertEqual(rems, [])

    def test_sent_once_is_not_sent_again(self):
        sent = self.record("2027-01-05T000000_africa_dev_data", "repadd Stellar https://github.com/org/a\n")
        adds, rems = self.upstream.build([self.row("Stellar", "https://github.com/org/a"), self.row("Base", "https://github.com/org/b")], set(), sent)
        self.assertEqual(adds, ["repadd Base https://github.com/org/b"])
        self.assertEqual(rems, [])

    def test_removed_here_after_sending_is_removed_upstream_once(self):
        sent = self.record("2027-01-05T000000_africa_dev_data", 'repadd "BNB Chain" https://github.com/org/a\nrepadd Base https://github.com/org/b\n')
        adds, rems = self.upstream.build([self.row("Base", "https://github.com/org/b")], {"https://github.com/org/b"}, sent)
        self.assertEqual(adds, [])
        self.assertEqual(rems, ['reprem "BNB Chain" https://github.com/org/a'])
        sent = self.record("2027-04-05T000000_africa_dev_data", 'reprem "BNB Chain" https://github.com/org/a\n')
        self.assertEqual(self.upstream.build([self.row("Base", "https://github.com/org/b")], set(), sent), ([], []))

    def test_never_removes_what_electric_capital_found_itself(self):
        # org/c is tracked by Electric Capital, was never sent by us, and was removed here.
        adds, rems = self.upstream.build([], {"https://github.com/org/c"}, self.upstream.sent_before(self.tmp))
        self.assertEqual((adds, rems), ([], []))

    def test_reclassified_here_moves_upstream(self):
        sent = self.record("2027-01-05T000000_africa_dev_data", "repadd Ethereum https://github.com/org/a\n")
        adds, rems = self.upstream.build([self.row("Scroll", "https://github.com/org/a")], set(), sent)
        self.assertEqual(adds, ["repadd Scroll https://github.com/org/a"])
        self.assertEqual(rems, ["reprem Ethereum https://github.com/org/a"])

    def test_reclassified_after_electric_capital_tracks_it(self):
        # The usual case: Electric Capital merged what we sent, so it tracks org/a.
        sent = self.record("2027-01-05T000000_africa_dev_data", "repadd Ethereum https://github.com/org/a\n")
        adds, rems = self.upstream.build([self.row("Scroll", "https://github.com/org/a")], {"https://github.com/org/a"}, sent,
                                         {"Ethereum", "Scroll"})
        self.assertEqual(adds, ["repadd Scroll https://github.com/org/a"])
        self.assertEqual(rems, ["reprem Ethereum https://github.com/org/a"])

    def test_renamed_by_electric_capital_sends_nothing(self):
        # Electric Capital renamed "Liquidium Finance" and moved org/a itself; the registry followed.
        sent = self.record("2027-01-05T000000_africa_dev_data", 'repadd "Liquidium Finance" https://github.com/org/a\n')
        tracked, live = {"https://github.com/org/a"}, {"Liquidium"}
        current = [self.row("Liquidium", "https://github.com/org/a")]
        self.assertEqual(self.upstream.build(current, tracked, sent, live), ([], []))
        self.assertEqual(self.upstream.stranded(current, tracked, sent, live), [])

    def test_removed_after_a_rename_is_left_to_a_maintainer(self):
        sent = self.record("2027-01-05T000000_africa_dev_data", 'repadd "Liquidium Finance" https://github.com/org/a\n')
        tracked, live = {"https://github.com/org/a"}, {"Liquidium"}
        self.assertEqual(self.upstream.build([], tracked, sent, live), ([], []))
        self.assertEqual(self.upstream.stranded([], tracked, sent, live), ["https://github.com/org/a"])
        self.assertEqual(self.upstream.stranded([], set(), sent, live), [])  # Electric Capital no longer has it


class EcosystemRefreshTest(unittest.TestCase):
    def test_compare_reports_new_gone_and_names_still_in_use(self):
        import refresh_ecosystems
        added, removed, broken = refresh_ecosystems.compare(
            {"Stellar", "Liquidium Finance", "Old Chain"}, {"Stellar", "Liquidium", "Robinhood Chain"}, {"Stellar", "Liquidium Finance"})
        self.assertEqual(added, ["Liquidium", "Robinhood Chain"])
        self.assertEqual(removed, ["Liquidium Finance", "Old Chain"])
        self.assertEqual(broken, ["Liquidium Finance"])


class WholeRegistryTest(unittest.TestCase):
    def test_repository_itself_is_valid(self):
        rep = validate.Report()
        validate.check_whole(registry.ROOT, rep)
        self.assertEqual(rep.errors, [], rep.errors)


if __name__ == "__main__":
    unittest.main()
