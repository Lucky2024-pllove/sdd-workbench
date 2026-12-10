"""Run the synthetic single-use challenge case with a disposable SQLite database."""

import argparse
import hashlib
import hmac
import json
import secrets
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

START = 1_900_000_000
EXPIRY = START + 60


class ChallengeStore:
    """An executable transaction boundary. The injected time and identity are trusted fixture data."""

    def __init__(self, path: Path):
        self.path = path
        self.secret = secrets.token_bytes(32)
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE challenge (
                    id TEXT PRIMARY KEY, subject TEXT NOT NULL, purpose TEXT NOT NULL,
                    proof TEXT NOT NULL, expires INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE authorization (
                    request_id TEXT PRIMARY KEY, challenge_id TEXT UNIQUE NOT NULL REFERENCES challenge(id),
                    fingerprint TEXT NOT NULL
                );
            """)

    def fingerprint(self, *fields: str) -> str:
        raw = json.dumps(fields, separators=(",", ":")).encode()
        return hmac.new(self.secret, raw, hashlib.sha256).hexdigest()

    def issue(self, challenge: str, code: str) -> None:
        proof = self.fingerprint(challenge, code)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT INTO challenge(id,subject,purpose,proof,expires) VALUES (?,?,?,?,?)",
                (challenge, "sample-user", "sign-in", proof, EXPIRY),
            )

    def redeem(
        self,
        challenge: str,
        request: str,
        code: str,
        *,
        now: int = START,
        subject: str = "sample-user",
        purpose: str = "sign-in",
        permitted: bool = True,
        barrier: Barrier | None = None,
        abort_before_commit: bool = False,
    ) -> str:
        """Return consumed for a new grant, replay for a matching receipt, or denied."""
        if not permitted:
            return "denied"
        fingerprint = self.fingerprint(challenge, subject, purpose, code)
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            if barrier:
                barrier.wait(timeout=10)
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT fingerprint FROM authorization WHERE request_id=?", (request,)
            ).fetchone()
            if prior:
                return "replay" if hmac.compare_digest(prior[0], fingerprint) else "denied"
            result = db.execute(
                "UPDATE challenge SET used=1 WHERE id=? AND subject=? AND purpose=? "
                "AND proof=? AND expires>? AND used=0",
                (challenge, subject, purpose, self.fingerprint(challenge, code), now),
            )
            if result.rowcount != 1:
                return "denied"
            db.execute(
                "INSERT INTO authorization VALUES (?,?,?)", (request, challenge, fingerprint)
            )
            if abort_before_commit:
                raise RuntimeError("injected pre-commit failure")
            return "consumed"

    def counts(self, challenge: str) -> tuple[int, int]:
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT used, (SELECT count(*) FROM authorization WHERE challenge_id=challenge.id) "
                "FROM challenge WHERE id=?",
                (challenge,),
            ).fetchone()


def race(store: ChallengeStore, challenge: str, code: str, *, same_request=False) -> list[str]:
    start = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(store.redeem, challenge, f"{challenge}-{suffix}", code, barrier=start)
            for suffix in ("a", "a" if same_request else "b")
        ]
        return sorted(future.result(timeout=20) for future in futures)


def assert_single_result(results: list[str], persisted: tuple[int, int]) -> None:
    """Compare observed outcomes and the actual authorization count to AC-01."""
    if sorted(results) != ["consumed", "denied"] or persisted != (1, 1):
        raise AssertionError("expected exactly one consumption and authorization")


def verify(rounds: int = 100) -> dict:
    if rounds < 1:
        raise ValueError("rounds must be positive")
    with tempfile.TemporaryDirectory(prefix="sdd-otp-") as folder:
        store = ChallengeStore(Path(folder) / "fixture.sqlite")
        for number in range(rounds):
            key = f"challenge-{number}"
            store.issue(key, "123456")
            results = race(store, key, "123456")
            assert_single_result(results, store.counts(key))
        store.issue("retry", "654321")
        if race(store, "retry", "654321", same_request=True) != ["consumed", "replay"]:
            raise AssertionError("same request must replay exactly once")
        if store.counts("retry") != (1, 1):
            raise AssertionError("retry duplicated a side effect")
    return {
        "independentRaces": rounds,
        "consumptionsPerRace": 1,
        "grantsPerRace": 1,
        "sameRequest": ["consumed", "replay"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=100)
    print(json.dumps(verify(parser.parse_args().rounds)))
