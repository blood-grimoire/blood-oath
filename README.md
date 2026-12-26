<p align="center"><img src="assets/logo.png" alt="Blood Oath" width="280"></p>

# Blood Oath

**Status:** ✅ CAST — built and verified 2026-12-25
**Stance:** Jailed — **Capabilities:** `std.sys.Stdio` only, plus the command line argument read. The compiler proves this spell cannot read files, read the environment beyond its arguments, or touch a network. The spell holds no keys and contains no signing code path.
**Writing:** Ledger (the third writing). This chapter marks no COM gate passed; the battery stands 0/12.

Bind an approval to an exact transaction digest, so a yes names one transaction and no other. An approval spoken over a summary can drift: the summary can name the wrong fee, the wrong destination, or the wrong amount, and the approver cannot see the drift. The oath removes the summary from the path. The approver names a digest. The digest names exact bytes. One changed byte makes a different digest and breaks the oath.

The oath is a digest binding, not a signature. The oath proves which bytes were approved. The oath does not prove who approved them — any party can compute an oath for any approver name. Authentication of the approver belongs to the independent signing boundary, and this spell holds no part of it. The spell never signs. The spell never submits.

## Protocol

```
$ blood_oath bind alice 120000228000000024000030396140000000000F4240...
OATH approver=alice digest=<64 hex> oath=<64 hex>     # exit 0

$ blood_oath verify alice 120000228000000024000030396140000000000F4240... <oath>
OATH verdict=bound                                     # exit 0
OATH verdict=broken                                    # exit 1, any byte changed
```

The digest is the transaction ID form: SHA-512Half of the prefix `0x54584E00` followed by the blob bytes. The digest comes from the shared package — the spell calls `xrpl.tx_id` from `blood-xrpl` and holds no copy of that code. The oath value is this spell's own algorithm: SHA-512Half of the byte string `OATH` followed by the 32 digest bytes followed by the approver bytes in UTF-8.

The binding is over exact bytes. The blob does not need to decode as a transaction, and the empty blob binds. Structural judgement of a transaction belongs to Ward and to Covenant, not to this spell.

The approver is a bare identifier token: letters, digits, dash, underscore. Errors print one line and exit 2: `OATH_ERROR approver_shape`, `OATH_ERROR bad_hex`, `OATH_ERROR oath_shape` (verify mode), `OATH_ERROR usage`. The full grammar stands in [SPELL.md](SPELL.md).

## Caller

`oath.py` is an independent Python implementation of the same written spec, plus the verification corpus:

- `python3 oath.py check` — runs both levels and prints the verdicts (needs xrpl-py on `PYTHONPATH` for the corpus build)

Level 1 builds blobs with xrpl-py — a Payment in XRP, a Payment with an IOU amount, a TrustSet, an OfferCreate, each signed by a throwaway wallet made in the run — plus byte strings that are not transactions at all. The Python digest (plain hashlib) must match the xrpl-py transaction ID on each signed blob, and the Blood bind line must match the Python digest and oath byte for byte. Each oath must then verify as bound.

Level 2 is adversarial. Every byte position of one corpus blob is flipped in turn, and the oath must break every time. The named cases cover a wrong approver, an oath with one hex digit changed, a truncated blob, the empty blob, an approver with a space, an approver with a quote, a malformed oath, a short oath, bad blob hex, an unknown mode, and a wrong arity. Each case states its expected line and exit code in the script.

Level 3 is qualification. It is not claimed.

## Receipts (2026-12-25)

- `blood check` ok · `blood lint` 0 findings · `blood test` **6/6** for this spell. Scope note, reconciled in Batch C.1: the 57 count that an earlier draft of this chapter called a workspace total is the blood-xrpl package-root suite at Batch C close (45 prior tests plus 12 new). No workspace-total run of 57 exists. The package suite stands at 75/75 after Batch C.1.
- Binary: `blood_oath`, 199,720 bytes, native ELF
- Level 1 cross-check: **AGREE 16/16** — 8 corpus blobs, bind and verify each, digest and oath byte for byte; the Python digest matches the xrpl-py 5.2.0 transaction ID on every signed blob
- Level 2 adversarial: **PASS 14/14** — byte flips **176/176 broken** (every position of a 176-byte signed Payment blob), plus the 13 named cases

## The law

Blood is an early pre-alpha language. Nothing in this org touches keys, payments, or production systems. Every spell declares its reach in its own source, and the compiler enforces the declaration. A manifest describes intent. Only the compiler, the execution environment, and independent tests enforce it.

*Agents bound by Blood.*
