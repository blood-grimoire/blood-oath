#!/usr/bin/env python3
"""Blood Oath — independent Python cross-check.

This is a second, separate implementation of the Oath rules,
written from the same written spec (see SPELL.md) — not a port of
the Blood source. The court's standard: both implementations must
agree on the digest and the oath, byte for byte, over the corpus,
or the spell does not count as verified.

The digest is the transaction ID form: SHA-512Half of the prefix
0x54584E00 followed by the blob bytes. The Python digest here is
plain hashlib. The corpus layer also checks that digest against
xrpl-py's own transaction ID for the same blob, so the Python
side is pinned to the oracle as well.

The oath is SHA-512Half of the byte string "OATH" followed by
the 32 digest bytes followed by the approver bytes in UTF-8.

Two levels run here:

Level 1 — agreement. Blobs built by xrpl-py (a Payment, a
TrustSet, an OfferCreate, each signed by a throwaway wallet made
in this run), plus arbitrary byte strings that are not
transactions at all. The oath binds bytes. It does not need the
blob to decode. Both implementations must agree on every line.

Level 2 — adversarial. For one corpus blob, every single byte
position is flipped in turn, and the oath must break every time.
Then the named cases: a wrong approver, an oath with one hex
digit changed, a truncated blob, the empty blob, an approver
with a space, an approver with a quote, a malformed oath, a bad
blob hex, an unknown mode. Each case states its expected line
and exit code, and the check holds the binary to both.

Level 3 — qualification. Not claimed. The chapter says so.

Usage:
    python3 oath.py check     # both levels, print the verdicts
Needs xrpl-py on PYTHONPATH for the corpus build.
"""

import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BINARY = HERE / "blood_oath"

TXN_PREFIX = bytes.fromhex("54584E00")


def sha512half(data: bytes) -> bytes:
    return hashlib.sha512(data).digest()[:32]


def py_digest(blob: bytes) -> bytes:
    return sha512half(TXN_PREFIX + blob)


def py_oath(approver: str, blob: bytes) -> bytes:
    return sha512half(b"OATH" + py_digest(blob) + approver.encode("utf-8"))


def run_binary(args):
    proc = subprocess.run([str(BINARY)] + args, capture_output=True, text=True)
    return proc.stdout, proc.returncode


def build_corpus():
    """(label, approver, blob) triples. Transactions from xrpl-py,
    signed by a throwaway wallet generated in this run."""
    from xrpl.core import keypairs
    from xrpl.models.transactions import OfferCreate, Payment, TrustSet
    from xrpl.transaction import sign
    from xrpl.wallet import Wallet

    seed = keypairs.generate_seed()
    wallet = Wallet.from_seed(seed)
    other = "r9cZA1mLK5R5Am25ArfXFmqgNwjZgnfk59"
    corpus = []

    txs = [
        ("payment-xrp", Payment(
            account=wallet.classic_address, destination=other,
            amount="2500000", fee="12", sequence=4242,
            flags=2147483648)),
        ("payment-iou", Payment(
            account=wallet.classic_address, destination=other,
            amount={"currency": "USD", "value": "10.5", "issuer": other},
            fee="12", sequence=4243, flags=2147483648)),
        ("trustset", TrustSet(
            account=wallet.classic_address,
            limit_amount={"currency": "USD", "value": "1000",
                          "issuer": other},
            fee="12", sequence=4244)),
        ("offercreate", OfferCreate(
            account=wallet.classic_address, taker_gets="1000000",
            taker_pays={"currency": "USD", "value": "25",
                        "issuer": other},
            fee="12", sequence=4245)),
    ]
    approvers = ["alice", "mike-1", "court_clerk"]
    for i, (label, tx) in enumerate(txs):
        signed = sign(tx, wallet)
        blob = bytes.fromhex(signed.blob())
        oracle = signed.get_hash().lower()
        mine = py_digest(blob).hex()
        if oracle != mine:
            raise SystemExit(
                f"ORACLE DISAGREE {label}: xrpl-py {oracle} != hashlib {mine}")
        corpus.append((label, approvers[i % len(approvers)], blob))

    corpus.append(("arbitrary-text", "alice",
                   b"these bytes are not a transaction"))
    corpus.append(("arbitrary-range", "bob-2", bytes(range(256))))
    corpus.append(("single-zero", "alice", b"\x00"))
    corpus.append(("empty", "alice", b""))
    return corpus


def level1(corpus):
    agreed = 0
    for label, approver, blob in corpus:
        blob_hex = blob.hex()
        out, code = run_binary(["bind", approver, blob_hex])
        want = (f"OATH approver={approver} digest={py_digest(blob).hex()} "
                f"oath={py_oath(approver, blob).hex()}\n")
        if code == 0 and out == want:
            agreed += 1
        else:
            print(f"LEVEL1 DISAGREE {label}: got ({code}) {out!r} "
                  f"want (0) {want!r}")
        # The same oath must verify as bound in the same run.
        out2, code2 = run_binary(
            ["verify", approver, blob_hex, py_oath(approver, blob).hex()])
        if code2 == 0 and out2 == "OATH verdict=bound\n":
            agreed += 1
        else:
            print(f"LEVEL1 VERIFY DISAGREE {label}: got ({code2}) {out2!r}")
    total = 2 * len(corpus)
    print(f"LEVEL1 {'AGREE' if agreed == total else 'DISAGREE'} "
          f"{agreed}/{total}")
    return agreed == total


def level2(corpus):
    # The base blob: the signed Payment, long enough to matter.
    label, approver, blob = corpus[0]
    oath_hex = py_oath(approver, blob).hex()
    cases = []  # (name, args, want_out, want_code)

    flips = 0
    flips_broken = 0
    for pos in range(len(blob)):
        mutated = bytearray(blob)
        mutated[pos] = mutated[pos] ^ 0x01
        out, code = run_binary(
            ["verify", approver, bytes(mutated).hex(), oath_hex])
        flips += 1
        if code == 1 and out == "OATH verdict=broken\n":
            flips_broken += 1
        else:
            print(f"LEVEL2 FLIP HELD at byte {pos}: got ({code}) {out!r}")
    cases.append((f"byte flips ({flips} positions)",
                  flips_broken == flips))

    def expect(name, args, want_out, want_code):
        out, code = run_binary(args)
        ok = out == want_out and code == want_code
        if not ok:
            print(f"LEVEL2 FAIL {name}: got ({code}) {out!r} "
                  f"want ({want_code}) {want_out!r}")
        cases.append((name, ok))

    expect("wrong approver",
           ["verify", "alice2", blob.hex(), oath_hex],
           "OATH verdict=broken\n", 1)
    changed = ("0" if oath_hex[0] != "0" else "1") + oath_hex[1:]
    expect("oath one hex digit changed",
           ["verify", approver, blob.hex(), changed],
           "OATH verdict=broken\n", 1)
    expect("truncated blob",
           ["verify", approver, blob[:-1].hex(), oath_hex],
           "OATH verdict=broken\n", 1)
    expect("empty blob binds",
           ["bind", "alice", ""],
           f"OATH approver=alice digest={py_digest(b'').hex()} "
           f"oath={py_oath('alice', b'').hex()}\n", 0)
    expect("empty blob verifies",
           ["verify", "alice", "", py_oath("alice", b"").hex()],
           "OATH verdict=bound\n", 0)
    expect("approver with a space",
           ["bind", "al ice", blob.hex()],
           "OATH_ERROR approver_shape\n", 2)
    expect("approver with a quote",
           ["bind", 'al"ice', blob.hex()],
           "OATH_ERROR approver_shape\n", 2)
    expect("malformed oath hex",
           ["verify", approver, blob.hex(), "z" * 64],
           "OATH_ERROR oath_shape\n", 2)
    expect("short oath",
           ["verify", approver, blob.hex(), "abcd"],
           "OATH_ERROR oath_shape\n", 2)
    expect("bad blob hex",
           ["bind", approver, "zz"],
           "OATH_ERROR bad_hex\n", 2)
    expect("odd blob hex",
           ["bind", approver, "0"],
           "OATH_ERROR bad_hex\n", 2)
    expect("unknown mode",
           ["bless", approver, blob.hex()],
           "OATH_ERROR usage\n", 2)
    expect("wrong arity",
           ["bind", approver],
           "OATH_ERROR usage\n", 2)

    passed = sum(1 for _name, ok in cases if ok)
    print(f"LEVEL2 {'PASS' if passed == len(cases) else 'FAIL'} "
          f"{passed}/{len(cases)} (byte flips {flips_broken}/{flips})")
    return passed == len(cases)


def main():
    if len(sys.argv) != 2 or sys.argv[1] != "check":
        print("usage: python3 oath.py check")
        return 2
    if not BINARY.exists():
        print(f"missing binary: {BINARY}")
        return 2
    corpus = build_corpus()
    ok1 = level1(corpus)
    ok2 = level2(corpus)
    return 0 if (ok1 and ok2) else 1


if __name__ == "__main__":
    sys.exit(main())
