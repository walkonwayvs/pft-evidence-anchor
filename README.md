# pft-evidence-anchor

Produces an independent **availability + anchoring receipt** for a [Post Fiat](https://postfiat.org)
task's evidence, using public data only.

When a Task Node task is rewarded, its evidence is pinned to IPFS and the reward
transaction anchors it on-chain: the transaction's memo embeds the evidence CID
and the task ID. The network *says* the evidence is published and anchored — but
nothing independently checks it. `pft-evidence-anchor` does: it confirms the
evidence CID is retrievable, its encrypted envelope is well-formed, and the CID is
actually referenced by the reward transaction's on-chain memo. It outputs a
receipt anyone can reproduce.

## What it proves — and what it doesn't

**It proves**, for a task's evidence CID:
- the evidence object is **retrievable** from public IPFS gateways,
- the **encrypted envelope** is structurally well-formed,
- the CID is **anchored on-chain** — the reward transaction's memo contains that
  exact CID (and, if supplied, the matching task ID).

**It does not** decrypt the evidence, judge task quality, or independently
recompute the CID from the fetched bytes. The evidence CIDs are IPFS CIDv1
(dag-pb/UnixFS), so retrieval is **gateway-trusted**: a public gateway validates
content-addressing when it serves the CID, and this tool relies on that rather
than re-deriving it. Every check is from public data, so anyone can reproduce the
receipt.

## The checks

| Check | What it verifies |
|---|---|
| C1 cid present | a well-formed CID (Qm… / bafy… / bafk…) was supplied |
| C2 retrievable | the CID is fetchable from a public IPFS gateway (gateway-trusted) |
| C3 envelope valid | the fetched object is a well-formed encrypted evidence envelope |
| C4 anchored on-chain | **core check** — the reward transaction's memo contains the CID (and task ID) |

Verdict: **VERIFIED**, **VERIFIED_WITH_WARNINGS**, or **FAILED**. Exits non-zero on failure.

## Usage

Assemble one JSON file describing the task's anchoring:

```json
{
  "task_id": "task_bc16...",
  "cid": "QmP8yZ16UVMcrauDkS1vpE3i3CfAD6ad8MEJUr9WNRUXNf",
  "tx_hash": "6A78BA85...C655",
  "memo_hex": "0A2E516D50..."
}
```

- **cid** — the evidence CID from the task's Forensics (CIDs · IPFS payloads).
- **tx_hash** — the reward transaction hash.
- **memo_hex** — the reward transaction's `MemoData` (hex), from the explorer's Raw JSON.

Then run:

```bash
python3 pft_evidence_anchor.py anchor.json
# anchor-only check, no live IPFS fetch:
python3 pft_evidence_anchor.py anchor.json --no-fetch
```

It writes `evidence-anchor-<task>.md` and `.json` — a receipt with the gateway
used, the retrieved bytes' SHA-256, and the per-check results.

## Examples

[`examples/`](examples/) contains a real anchored-evidence receipt. The
`tests/broken-*.json` fixtures show the verifier catching a CID that isn't in the
memo (anchor failure) and a malformed CID.

## Tests

```bash
python3 tests/run_tests.py
```

Runs the verifier against a real anchored case (expected VERIFIED) and broken
fixtures (expected FAILED, with the specific check that must fail). Uses
`--no-fetch`, so it runs offline.

## Requirements

Python 3.8+, standard library only.

## Scope

Part of a set of independent Post Fiat verification tools:
[pft-round-audit](https://github.com/walkonwayvs/pft-round-audit),
[pft-task-audit](https://github.com/walkonwayvs/pft-task-audit),
[pft-qa-reports](https://github.com/walkonwayvs/pft-qa-reports).

## License

MIT — see [LICENSE](LICENSE).
