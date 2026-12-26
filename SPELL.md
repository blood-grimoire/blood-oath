# Blood Oath — the spell

**Status:** Cast

## Purpose

The spell binds an approval to an exact transaction digest. A yes names one transaction and no other. The spell takes an approver name and a blob in hex. The spell prints the digest and the oath. A second mode takes the same inputs plus an oath. The second mode prints whether the oath still binds.

## The oath is not a signature

The oath is a digest binding. The oath is not a signature. The oath proves which bytes were approved. The oath does not prove who approved them. Any party can compute an oath for any approver name. Authentication of the approver belongs to the independent signing boundary. This spell holds no part of that boundary. The spell never signs. The spell never submits. The spell holds no keys.

## Why this spell exists

An approval spoken over a summary can drift. A summary can name the wrong fee, the wrong destination, or the wrong amount, and the approver cannot see the drift. The oath removes the summary from the path. The approval names a digest. The digest names exact bytes. One changed byte makes a different digest and breaks the oath.

## Stance

- **Stance:** Jailed.
- **Declared capabilities:** `std.sys.Stdio` only, plus the argument read.
- **Enforced restriction:** the Blood compiler enforces the capability jail. The spell declares no Fs, Env, or Net service, and `main` provides none beyond the host argument read, so the compiled binary cannot read files, read the environment beyond its arguments, or open a socket. No other mechanism restricts this spell, and none is claimed.

## The binding

The digest is the transaction ID form. The digest is SHA-512Half of the prefix `0x54584E00` followed by the blob bytes. The digest comes from the shared package. The spell calls `xrpl.tx_id` from `blood-xrpl` and holds no copy of that code.

The oath value is this spell's own algorithm. The oath is SHA-512Half of one byte string. The byte string is the ASCII text `OATH`, then the 32 digest bytes, then the approver bytes in UTF-8.

SHA-512Half means the first 32 bytes of SHA-512.

## The binding is over exact bytes

The blob does not need to decode as a transaction. Any byte string binds, and the empty byte string binds. The spell makes no structural judgement of the blob. Structural judgement belongs to Ward and to Covenant. This spell answers one question only. Does this oath bind this approver to these exact bytes.

## Protocol

The spell reads the command line. The spell prints one line. The exit code carries the verdict.

Bind mode:

```
blood_oath bind <approver> <blob-hex>
```

- Output: `OATH approver=<approver> digest=<64 hex> oath=<64 hex>`
- Exit code: 0.

Verify mode:

```
blood_oath verify <approver> <blob-hex> <oath-hex>
```

- Output: `OATH verdict=bound` with exit code 0.
- Output: `OATH verdict=broken` with exit code 1.
- One byte changed anywhere in the blob breaks the oath.
- A different approver breaks the oath.
- An oath in upper case hex still binds. The spell folds the case before the comparison.

## The approver token

An approver is a bare identifier token. The token holds letters, digits, dash, and underscore. The token holds at least one character. Any other shape earns `OATH_ERROR approver_shape` and exit code 2. A space or a quote in the name earns that refusal.

## Errors

Each error prints one line and exits with code 2.

1. `OATH_ERROR usage` — an unknown mode, or a wrong number of arguments.
2. `OATH_ERROR approver_shape` — the approver is not a bare token.
3. `OATH_ERROR bad_hex` — the blob text is not decodable as hex. An odd length fails. A non-hex character fails.
4. `OATH_ERROR oath_shape` — the oath text is not exactly 64 hex characters. This check runs in verify mode only.

The checks run in the order above. The mode and the arity stand first. The approver shape stands second. The blob hex stands third. The oath shape stands last.

## Limits

The spell holds the blob in memory. The spell imposes no byte limit of its own. A caller that needs a limit runs Blood Measure over the input first.

## Failure modes

- A broken oath is a verdict, not a crash. Verify mode prints the verdict and exits 1.
- A malformed input is an error line, not a crash. The spell prints the named error and exits 2.
- The spell does no network work and no file work. No mode reaches a node, a wallet, or a ledger.

## Verification

Three levels are the court's standard.

- Level 1 stands done. A Python cross-check builds blobs with xrpl-py and compares the digest and the oath byte for byte. The corpus holds a Payment in XRP, a Payment with an IOU amount, a TrustSet, an OfferCreate, and byte strings that are not transactions at all. The Python digest also matches the xrpl-py transaction ID on each signed blob.
- Level 2 stands done. The cross-check flips every byte position of one corpus blob in turn. The oath breaks every time. The named cases cover a wrong approver, a changed oath digit, a truncated blob, the empty blob, and the shape refusals.
- Level 3 stands open. Qualification is not claimed. No independent review has run. The chapter says so plainly.

## Communion battery

This spell speaks to no COM gate on its own claim. The battery stands 0/12 until a dedicated qualification run.
