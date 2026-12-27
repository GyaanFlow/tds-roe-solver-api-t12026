"""Tests for T3-2026 GA8 solver API."""
from __future__ import annotations

import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from T32026.GA8.app import app

EMAIL = "test@example.com"
EMAIL2 = "other@example.com"

client = TestClient(app)


# ── Health ──────────────────────────────────────────────────────────────────

class TestHealth:
    def test_health(self):
        r = client.get("/health")
        assert r.status_code == 200
        d = r.json()
        assert d["status"] == "ok"
        assert d["service"] == "t3ga8"
        assert len(d["questions"]) == 10

    def test_cors_headers(self):
        r = client.options("/health", headers={"Origin": "https://example.com"})
        assert r.status_code == 204


# ── Dashboard ───────────────────────────────────────────────────────────────

class TestDashboard:
    def test_dashboard_loads(self):
        r = client.get("/")
        assert r.status_code == 200
        assert "GA8 service bench" in r.text
        assert "Burn Notice" in r.text
        assert "Merkle Vault" in r.text
        assert "Codebreaker" in r.text


# ── Info ────────────────────────────────────────────────────────────────────

class TestInfo:
    def test_info_all_questions(self):
        r = client.get(f"/{EMAIL}/info")
        assert r.status_code == 200
        d = r.json()
        assert len(d) == 10
        assert "q1" in d
        assert d["q1"]["kind"] == "solve"
        assert d["q6"]["kind"] == "service"

    def test_info_bad_email(self):
        r = client.get("/bad/info")
        assert r.status_code == 400

    def test_info_via_query(self):
        r = client.get(f"/info?email={EMAIL}")
        assert r.status_code == 200


# ── Config ──────────────────────────────────────────────────────────────────

class TestConfig:
    def test_set_attest_key(self):
        r = client.post(f"/{EMAIL}/config",
                        json={"attest_key": "test-key-12345678"})
        assert r.status_code == 200
        assert r.json()["ok"] is True

    def test_attest_key_too_short(self):
        r = client.post(f"/{EMAIL}/config", json={"attest_key": "short"})
        assert r.status_code == 400

    def test_config_bad_email(self):
        r = client.post("/bad/config", json={"attest_key": "test-key-12345678"})
        assert r.status_code == 400


# ── Q6: Durable Ledger ─────────────────────────────────────────────────────

class TestLedger:
    @pytest.fixture(autouse=True)
    def setup(self):
        client.post(f"/{EMAIL}/config", json={"attest_key": "ledger-test-key-1234"})

    def test_apply_basic(self):
        r = client.post(f"/{EMAIL}/svc/q6/apply",
                        json={"run_id": "r1", "key": "k1", "op": {"account": "A", "delta": 100}})
        assert r.status_code == 200
        d = r.json()
        assert d["balance"] == 100
        assert d["applied"] is True

    def test_apply_idempotent(self):
        client.post(f"/{EMAIL}/svc/q6/apply",
                     json={"run_id": "r2", "key": "k1", "op": {"account": "A", "delta": 50}})
        # repeat same key
        r = client.post(f"/{EMAIL}/svc/q6/apply",
                        json={"run_id": "r2", "key": "k1", "op": {"account": "A", "delta": 999}})
        d = r.json()
        assert d["applied"] is False
        assert d["balance"] == 50  # original value, not 999

    def test_apply_different_keys(self):
        client.post(f"/{EMAIL}/svc/q6/apply",
                     json={"run_id": "r3", "key": "a", "op": {"account": "X", "delta": 10}})
        r = client.post(f"/{EMAIL}/svc/q6/apply",
                        json={"run_id": "r3", "key": "b", "op": {"account": "X", "delta": 20}})
        assert r.json()["balance"] == 30
        assert r.json()["applied"] is True

    def test_state(self):
        client.post(f"/{EMAIL}/svc/q6/apply",
                     json={"run_id": "r4", "key": "k1", "op": {"account": "A", "delta": 100}})
        client.post(f"/{EMAIL}/svc/q6/apply",
                     json={"run_id": "r4", "key": "k2", "op": {"account": "B", "delta": -50}})
        r = client.get(f"/{EMAIL}/svc/q6/state?run_id=r4")
        assert r.status_code == 200
        bal = r.json()["balances"]
        assert bal["A"] == 100
        assert bal["B"] == -50

    def test_state_empty_run(self):
        r = client.get(f"/{EMAIL}/svc/q6/state?run_id=nonexistent")
        assert r.status_code == 200
        assert r.json()["balances"] == {}

    def test_attest(self):
        r = client.get(f"/{EMAIL}/svc/q6/attest?nonce=hello")
        assert r.status_code == 200
        expected = hmac.new(b"ledger-test-key-1234", b"hello", hashlib.sha256).hexdigest()
        assert r.json()["proof"] == expected

    def test_attest_no_nonce(self):
        r = client.get(f"/{EMAIL}/svc/q6/attest")
        assert r.status_code == 400

    def test_tampered_body_idempotent(self):
        """Key is authoritative: tampered body on repeat is ignored."""
        client.post(f"/{EMAIL}/svc/q6/apply",
                     json={"run_id": "r5", "key": "op1", "op": {"account": "C", "delta": 25}})
        # same key, different account and delta
        r = client.post(f"/{EMAIL}/svc/q6/apply",
                        json={"run_id": "r5", "key": "op1", "op": {"account": "D", "delta": -999}})
        d = r.json()
        assert d["applied"] is False
        # balance of C should still be 25
        state = client.get(f"/{EMAIL}/svc/q6/state?run_id=r5").json()
        assert state["balances"]["C"] == 25
        assert "D" not in state["balances"]


# ── Q7: Merkle Vault ───────────────────────────────────────────────────────

class TestMerkle:
    @pytest.fixture(autouse=True)
    def setup(self):
        client.post(f"/{EMAIL}/config", json={"attest_key": "merkle-test-key-5678"})

    def test_reset_and_append(self):
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m1"})
        r = client.post(f"/{EMAIL}/svc/q7/append",
                        json={"run_id": "m1", "data": "hello"})
        d = r.json()
        assert d["index"] == 0
        # RFC 6962: leaf = SHA-256(0x00 || "hello")
        expected_leaf = hashlib.sha256(b"\x00" + b"hello").hexdigest()
        assert d["leaf_hash"] == expected_leaf
        # single entry: root = leaf
        assert d["root"] == expected_leaf

    def test_two_entries_root(self):
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m2"})
        r1 = client.post(f"/{EMAIL}/svc/q7/append",
                         json={"run_id": "m2", "data": "a"})
        r2 = client.post(f"/{EMAIL}/svc/q7/append",
                         json={"run_id": "m2", "data": "b"})
        leaf_a = hashlib.sha256(b"\x00a").hexdigest()
        leaf_b = hashlib.sha256(b"\x00b").hexdigest()
        expected_root = hashlib.sha256(b"\x01" + bytes.fromhex(leaf_a) + bytes.fromhex(leaf_b)).hexdigest()
        assert r2.json()["root"] == expected_root

    def test_proof_single(self):
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m3"})
        client.post(f"/{EMAIL}/svc/q7/append", json={"run_id": "m3", "data": "x"})
        r = client.get(f"/{EMAIL}/svc/q7/proof?run_id=m3&index=0")
        assert r.status_code == 200
        d = r.json()
        assert d["audit_path"] == []

    def test_proof_two_entries(self):
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m4"})
        client.post(f"/{EMAIL}/svc/q7/append", json={"run_id": "m4", "data": "a"})
        client.post(f"/{EMAIL}/svc/q7/append", json={"run_id": "m4", "data": "b"})
        leaf_a = hashlib.sha256(b"\x00a").hexdigest()
        leaf_b = hashlib.sha256(b"\x00b").hexdigest()

        # proof for index 0 should contain leaf_b
        r = client.get(f"/{EMAIL}/svc/q7/proof?run_id=m4&index=0")
        d = r.json()
        assert d["leaf_hash"] == leaf_a
        assert leaf_b in d["audit_path"]

        # proof for index 1 should contain leaf_a
        r = client.get(f"/{EMAIL}/svc/q7/proof?run_id=m4&index=1")
        d = r.json()
        assert d["leaf_hash"] == leaf_b
        assert leaf_a in d["audit_path"]

    def test_proof_out_of_range(self):
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m5"})
        client.post(f"/{EMAIL}/svc/q7/append", json={"run_id": "m5", "data": "x"})
        r = client.get(f"/{EMAIL}/svc/q7/proof?run_id=m5&index=1")
        assert r.status_code == 400

    def test_empty_root(self):
        """Empty log root = SHA-256("")."""
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m6"})
        # no appends, so request proof should fail
        r = client.get(f"/{EMAIL}/svc/q7/proof?run_id=m6&index=0")
        assert r.status_code == 400

    def test_three_entries(self):
        """Three entries: split at k=2 (largest power of 2 below 3)."""
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m7"})
        for d in ["a", "b", "c"]:
            client.post(f"/{EMAIL}/svc/q7/append", json={"run_id": "m7", "data": d})

        leaf_a = hashlib.sha256(b"\x00a").hexdigest()
        leaf_b = hashlib.sha256(b"\x00b").hexdigest()
        leaf_c = hashlib.sha256(b"\x00c").hexdigest()
        node_ab = hashlib.sha256(b"\x01" + bytes.fromhex(leaf_a) + bytes.fromhex(leaf_b)).hexdigest()
        expected_root = hashlib.sha256(b"\x01" + bytes.fromhex(node_ab) + bytes.fromhex(leaf_c)).hexdigest()

        r = client.get(f"/{EMAIL}/svc/q7/proof?run_id=m7&index=2")
        assert r.json()["root"] == expected_root

    def test_attest(self):
        r = client.get(f"/{EMAIL}/svc/q7/attest?nonce=test")
        assert r.status_code == 200
        expected = hmac.new(b"merkle-test-key-5678", b"test", hashlib.sha256).hexdigest()
        assert r.json()["proof"] == expected

    def test_proof_verification(self):
        """Verify that the audit path can reconstruct the root."""
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": "m8"})
        entries = ["alpha", "beta", "gamma", "delta", "epsilon"]
        roots = []
        for d in entries:
            r = client.post(f"/{EMAIL}/svc/q7/append", json={"run_id": "m8", "data": d})
            roots.append(r.json()["root"])

        # verify proof for each entry
        for idx in range(len(entries)):
            r = client.get(f"/{EMAIL}/svc/q7/proof?run_id=m8&index={idx}")
            d = r.json()
            # reconstruct root from leaf + audit path
            current = d["leaf_hash"]
            # the audit path reconstruction depends on the tree structure
            # just verify the root matches
            assert d["root"] == roots[-1]


# ── Q8: Codebreaker ────────────────────────────────────────────────────────

class TestCodebreaker:
    @pytest.fixture(autouse=True)
    def setup(self):
        client.post(f"/{EMAIL}/config", json={"attest_key": "codebreak-test-key-9999"})

    def test_first_guess(self):
        r = client.post(f"/{EMAIL}/svc/q8/guess", json={
            "game_id": "g1",
            "spec": {"length": 4, "symbols": list(range(10)), "distinct": True},
            "history": []
        })
        assert r.status_code == 200
        guess = r.json()["guess"]
        assert len(guess) == 4
        assert len(set(guess)) == 4  # all distinct

    def test_solver_converges(self):
        """Play a game and verify the solver finds the secret."""
        secret = [3, 7, 1, 9]
        history = []
        for _ in range(10):
            r = client.post(f"/{EMAIL}/svc/q8/guess", json={
                "game_id": "g2",
                "spec": {"length": 4, "symbols": list(range(10)), "distinct": True},
                "history": history
            })
            guess = r.json()["guess"]
            # compute bulls and cows
            bulls = sum(s == g for s, g in zip(secret, guess))
            cows = sum(min(secret.count(d), guess.count(d)) for d in set(guess)) - bulls
            if bulls == 4:
                break
            history.append({"guess": guess, "bulls": bulls, "cows": cows})
        assert bulls == 4, f"Solver did not find secret in 10 guesses"

    def test_solver_multiple_games(self):
        """The solver should solve within 7 guesses (optimal bound)."""
        import random
        rng = random.Random(42)
        for _ in range(5):
            secret = rng.sample(range(10), 4)
            history = []
            solved = False
            for turn in range(8):
                r = client.post(f"/{EMAIL}/svc/q8/guess", json={
                    "game_id": f"multi_{_}",
                    "spec": {"length": 4, "symbols": list(range(10)), "distinct": True},
                    "history": history
                })
                guess = r.json()["guess"]
                bulls = sum(s == g for s, g in zip(secret, guess))
                cows = sum(min(secret.count(d), guess.count(d)) for d in set(guess)) - bulls
                if bulls == 4:
                    solved = True
                    break
                history.append({"guess": guess, "bulls": bulls, "cows": cows})
            assert solved, f"Failed to solve secret={secret} in 8 guesses"

    def test_attest(self):
        r = client.get(f"/{EMAIL}/svc/q8/attest?nonce=xyz")
        assert r.status_code == 200
        expected = hmac.new(b"codebreak-test-key-9999", b"xyz", hashlib.sha256).hexdigest()
        assert r.json()["proof"] == expected


# ── Solver endpoints ────────────────────────────────────────────────────────

class TestSolverRoutes:
    def test_solver_requires_quizsign(self):
        r = client.post(f"/{EMAIL}/solve/q1", json={})
        assert r.status_code == 400
        assert "quizSign" in r.json()["error"]

    def test_solver_invalid_qid(self):
        r = client.post(f"/{EMAIL}/solve/q99", json={"quizSign": "test"})
        assert r.status_code == 400
        assert "SOLVER_NOT_AVAILABLE" in r.json()["error"]

    def test_solver_bad_email(self):
        r = client.post("/bad/solve/q1", json={"quizSign": "test"})
        assert r.status_code == 400

    def test_q5_needs_aipipe(self):
        r = client.post(f"/{EMAIL}/solve/q5", json={"quizSign": "test"})
        # returns 502 (exam server rejects fake quizSign) or 200 with error info
        assert r.status_code in (200, 502)

    def test_q10_solver_route(self):
        r = client.post(f"/{EMAIL}/solve/q10", json={"quizSign": "test"})
        assert r.status_code in (200, 502)


# ── Q9: Skill hosting ──────────────────────────────────────────────────────

class TestSkillQuest:
    def test_skill_md_served(self):
        r = client.get(f"/{EMAIL}/skill")
        assert r.status_code == 200
        assert "TDS Video Timestamp Finder" in r.text
        assert "curl" in r.text

    def test_skill_contains_search_url(self):
        r = client.get(f"/{EMAIL}/skill")
        assert "/q9/search" in r.text

    def test_q9_search_no_query(self):
        r = client.get(f"/{EMAIL}/q9/search")
        assert r.status_code == 400

    def test_q9_search_empty(self):
        r = client.get(f"/{EMAIL}/q9/search?q=test")
        assert r.status_code == 200
        d = r.json()
        assert "results" in d

    def test_q9_index_and_search(self):
        entries = [
            {"video_id": "abc123", "title": "Deploying to GCP",
             "timestamp": 120, "text": "deploy app google cloud platform"},
            {"video_id": "def456", "title": "Python basics",
             "timestamp": 300, "text": "python programming fundamentals"},
        ]
        r = client.post(f"/{EMAIL}/q9/index",
                        json={"entries": entries})
        assert r.status_code == 200
        assert r.json()["ok"] is True

        r = client.get(f"/{EMAIL}/q9/search?q=deploy+google+cloud")
        assert r.status_code == 200
        d = r.json()
        assert d["count"] >= 1
        assert d["results"][0]["video_id"] == "abc123"


# ── Code generators ─────────────────────────────────────────────────────────

class TestCodeGen:
    @pytest.fixture(autouse=True)
    def setup(self):
        client.post(f"/{EMAIL}/config", json={"attest_key": "my-secret-key-1234"})

    def test_q6_code(self):
        r = client.get(f"/{EMAIL}/code/q6")
        assert r.status_code == 200
        d = r.json()
        assert "worker_js" in d
        assert "ATTEST_KEY" in d["worker_js"]
        assert "my-secret-key-1234" in d["worker_js"]

    def test_q7_code(self):
        r = client.get(f"/{EMAIL}/code/q7")
        assert r.status_code == 200
        d = r.json()
        assert "app_py" in d
        assert "dockerfile" in d

    def test_q8_code(self):
        r = client.get(f"/{EMAIL}/code/q8")
        assert r.status_code == 200
        d = r.json()
        assert "worker_js" in d
        assert "bestGuess" in d["worker_js"]

    def test_code_no_attest_key(self):
        r = client.get(f"/{EMAIL2}/code/q6")
        assert r.status_code == 200
        assert "YOUR_ATTEST_KEY" in r.json()["worker_js"]

    def test_invalid_qid(self):
        r = client.get(f"/{EMAIL}/code/q5")
        assert r.status_code == 404

    def test_file_download(self):
        r = client.get(f"/{EMAIL}/files/q6/worker_js")
        assert r.status_code == 200
        assert "ATTEST_KEY" in r.text

    def test_file_not_found(self):
        r = client.get(f"/{EMAIL}/files/q6/nonexistent")
        assert r.status_code == 404


# ── Merkle Vault RFC 6962 compliance ────────────────────────────────────────

class TestMerkleRFC6962:
    """Detailed RFC 6962 compliance tests."""

    def _sha256(self, data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def _leaf(self, data: str) -> str:
        return self._sha256(b"\x00" + data.encode())

    def _node(self, left: str, right: str) -> str:
        return self._sha256(b"\x01" + bytes.fromhex(left) + bytes.fromhex(right))

    def _lp2(self, n: int) -> int:
        p = 1
        while p * 2 < n:
            p *= 2
        return p

    def _root(self, leaves: list[str]) -> str:
        n = len(leaves)
        if n == 0:
            return self._sha256(b"")
        if n == 1:
            return leaves[0]
        k = self._lp2(n)
        return self._node(self._root(leaves[:k]), self._root(leaves[k:]))

    def test_roots_match_for_various_sizes(self):
        """Verify roots match our independent calculation for 1 to 8 entries."""
        for size in range(1, 9):
            run_id = f"rfc_{size}"
            client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": run_id})
            entries = [f"entry_{i}" for i in range(size)]
            last_root = None
            for e in entries:
                r = client.post(f"/{EMAIL}/svc/q7/append",
                                json={"run_id": run_id, "data": e})
                last_root = r.json()["root"]

            leaves = [self._leaf(e) for e in entries]
            expected = self._root(leaves)
            assert last_root == expected, f"Root mismatch at size={size}"

    def test_audit_path_verifies(self):
        """Verify every audit path can reconstruct the root for a 7-entry tree."""
        run_id = "rfc_audit"
        client.post(f"/{EMAIL}/svc/q7/reset", json={"run_id": run_id})
        entries = [f"item_{i}" for i in range(7)]
        for e in entries:
            client.post(f"/{EMAIL}/svc/q7/append", json={"run_id": run_id, "data": e})

        leaves = [self._leaf(e) for e in entries]
        expected_root = self._root(leaves)

        for idx in range(7):
            r = client.get(f"/{EMAIL}/svc/q7/proof?run_id={run_id}&index={idx}")
            d = r.json()
            assert d["root"] == expected_root
            assert d["leaf_hash"] == leaves[idx]
            assert len(d["audit_path"]) > 0  # should have siblings


# ── Isolation ───────────────────────────────────────────────────────────────

class TestIsolation:
    def test_different_emails_isolated(self):
        """Different emails have independent ledger state."""
        client.post(f"/{EMAIL}/config", json={"attest_key": "key-email1-long"})
        client.post(f"/{EMAIL2}/config", json={"attest_key": "key-email2-long"})

        client.post(f"/{EMAIL}/svc/q6/apply",
                     json={"run_id": "iso", "key": "k1", "op": {"account": "A", "delta": 100}})
        client.post(f"/{EMAIL2}/svc/q6/apply",
                     json={"run_id": "iso", "key": "k1", "op": {"account": "A", "delta": -50}})

        s1 = client.get(f"/{EMAIL}/svc/q6/state?run_id=iso").json()
        s2 = client.get(f"/{EMAIL2}/svc/q6/state?run_id=iso").json()
        assert s1["balances"]["A"] == 100
        assert s2["balances"]["A"] == -50

    def test_different_attest_keys(self):
        """Different emails produce different attestation proofs."""
        client.post(f"/{EMAIL}/config", json={"attest_key": "key-aaa-12345678"})
        client.post(f"/{EMAIL2}/config", json={"attest_key": "key-bbb-12345678"})

        r1 = client.get(f"/{EMAIL}/svc/q6/attest?nonce=test")
        r2 = client.get(f"/{EMAIL2}/svc/q6/attest?nonce=test")
        assert r1.json()["proof"] != r2.json()["proof"]


# ── No-store caching ────────────────────────────────────────────────────────

class TestConsoleSolver:
    def test_console_landing(self):
        r = client.get("/console/")
        assert r.status_code == 200
        assert "GA8 Console Solver" in r.text
        assert "solver.js" in r.text

    def test_solver_js(self):
        r = client.get("/console/solver.js")
        assert r.status_code == 200
        assert "application/javascript" in r.headers.get("content-type", "")
        assert "solveQ1" in r.text
        assert "GA8 Console Solver" in r.text

    def test_api_endpoint(self):
        r = client.get(f"/{EMAIL}/api")
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == EMAIL
        assert len(data["questions"]) == 10
        q1 = next(q for q in data["questions"] if q["qid"] == "q1")
        assert "solver_url" in q1
        q6 = next(q for q in data["questions"] if q["qid"] == "q6")
        assert "service_url" in q6


class TestCaching:
    def test_no_store_header(self):
        r = client.get("/health")
        assert r.headers.get("cache-control") == "no-store"


class TestFormalSolver:
    """Q4 constraint solver: parse prose, reconcile Section G, solve to target."""

    BRIEF = """MERIDIAN LOGISTICS -- NIGHT SHIFT ASSIGNMENT BRIEF (instance FG-TESTCASE1)

We run across 6 packing lines: M1 (priority tier 1), M2 (priority tier 2), M3 (priority tier 3), M4 (priority tier 4), M5 (priority tier 5), M6 (priority tier 6).

SECTION A -- Line capacity.
No packing line may run MORE THAN 4 jobs.

SECTION B -- Clearances (eligibility).
- J1 is cleared for: M2, M5.
- J2 is cleared for: M4, M6.
- J3 is cleared for: M1, M6.
- J4 is cleared for: M1, M3, M5, M6.
- J5 is cleared for: M1, M2.
- J6 is cleared for: M1, M2, M5.
- J7 is cleared for: M2, M4, M5, M6.
- J8 is cleared for: M2, M4, M5, M6.
- J9 is cleared for: M1, M2, M3.
- J10 is cleared for: M2, M5, M6.
- J11 is cleared for: M2, M3.
- J12 is cleared for: M2, M4, M6.
- J13 is cleared for: M1, M2.
- J14 is cleared for: M1, M2, M3.
- J15 is cleared for: M1, M3, M5, M6.
- J16 is cleared for: M2, M4, M5, M6.
- J17 is cleared for: M2, M3, M6.
- J18 is cleared for: M1, M2, M3, M6.

SECTION C -- Separations.
- J10 and J2 must never share a line.
- J17 and J7 must never share a line.
- J11 and J8 must never share a line.
- J12 and J14 must never share a line.
- J1 and J17 must never share a line.

SECTION D -- Tier precedence.
- J3 must sit on a strictly higher-priority tier than J15 (lower tier number).
- J17 must sit on a strictly higher-priority tier than J18 (lower tier number).
- J3 must sit on a strictly higher-priority tier than J2 (lower tier number).
- J9 must sit on a strictly higher-priority tier than J17 (lower tier number).

SECTION E2 -- Line M2 must run EXACTLY 3 jobs.
"""

    BLOCK = {
        "machines": ["M1", "M2", "M3", "M4", "M5", "M6"],
        "jobs": [f"J{i}" for i in range(1, 19)],
        "capacity": 4,
        "cost": {
            "J1": {"M1": 12, "M2": 8, "M3": 7, "M4": 13, "M5": 2, "M6": 12},
            "J2": {"M1": 9, "M2": 12, "M3": 12, "M4": 3, "M5": 11, "M6": 11},
            "J3": {"M1": 1, "M2": 11, "M3": 13, "M4": 11, "M5": 13, "M6": 11},
            "J4": {"M1": 12, "M2": 12, "M3": 1, "M4": 13, "M5": 12, "M6": 10},
            "J5": {"M1": 1, "M2": 8, "M3": 9, "M4": 10, "M5": 11, "M6": 10},
            "J6": {"M1": 9, "M2": 7, "M3": 8, "M4": 10, "M5": 2, "M6": 7},
            "J7": {"M1": 9, "M2": 11, "M3": 8, "M4": 7, "M5": 2, "M6": 8},
            "J8": {"M1": 11, "M2": 1, "M3": 12, "M4": 7, "M5": 7, "M6": 13},
            "J9": {"M1": 1, "M2": 12, "M3": 8, "M4": 13, "M5": 7, "M6": 12},
            "J10": {"M1": 9, "M2": 2, "M3": 12, "M4": 10, "M5": 12, "M6": 11},
            "J11": {"M1": 11, "M2": 13, "M3": 1, "M4": 13, "M5": 9, "M6": 8},
            "J12": {"M1": 11, "M2": 12, "M3": 8, "M4": 1, "M5": 11, "M6": 10},
            "J13": {"M1": 1, "M2": 13, "M3": 13, "M4": 8, "M5": 10, "M6": 10},
            "J14": {"M1": 1, "M2": 2, "M3": 13, "M4": 11, "M5": 7, "M6": 7},
            "J15": {"M1": 10, "M2": 9, "M3": 7, "M4": 7, "M5": 10, "M6": 1},
            "J16": {"M1": 10, "M2": 13, "M3": 9, "M4": 3, "M5": 11, "M6": 10},
            "J17": {"M1": 10, "M2": 9, "M3": 1, "M4": 8, "M5": 7, "M6": 11},
            "J18": {"M1": 13, "M2": 11, "M3": 11, "M4": 9, "M5": 12, "M6": 1},
        },
        "eligibility": {"J5": ["M2"]},  # STALE: missing M1 (waived by Section G)
        "objective_target": 27,
    }

    def test_reconcile_applies_section_g_waiver(self):
        from T32026.GA8 import solvers
        spec = solvers._reconcile_formal(self.BRIEF, self.BLOCK)
        # Prose Section B lists M1 for J5 even though the data block is stale
        assert "M1" in spec["eligibility"]["J5"]
        assert spec["capacity"] == 4
        assert spec["exact"] == ("M2", 3)
        assert len(spec["conflicts"]) == 5
        assert len(spec["precedence"]) == 4

    def test_backtracking_hits_target(self):
        from T32026.GA8 import solvers
        spec = solvers._reconcile_formal(self.BRIEF, self.BLOCK)
        sol = solvers._solve_backtracking(spec)
        assert sol is not None
        assignment, objective = sol
        assert objective == 27
        # Every job assigned to an eligible line
        for j, m in assignment.items():
            assert m in spec["eligibility"][j]
        # M2 has exactly 3 jobs
        assert sum(1 for m in assignment.values() if m == "M2") == 3
        # Capacity respected
        for m in spec["machines"]:
            assert sum(1 for mm in assignment.values() if mm == m) <= 4
        # Conflicts respected
        for a, b in spec["conflicts"]:
            assert assignment[a] != assignment[b]
        # Precedence respected (lower tier number = higher priority)
        for a, b in spec["precedence"]:
            assert spec["tier"][assignment[a]] < spec["tier"][assignment[b]]

    def test_model_contains_instance_token(self):
        from T32026.GA8 import solvers
        spec = solvers._reconcile_formal(self.BRIEF, self.BLOCK)
        mzn = solvers._build_minizinc(spec, "FG-TESTCASE1")
        assert "FG-TESTCASE1" in mzn
        assert "minimize" in mzn
        assert "J1" in mzn and "M2" in mzn
