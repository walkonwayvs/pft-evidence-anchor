# Post Fiat Evidence Anchor Receipt

**Verdict: VERIFIED**

- Task: task_bc1648283985337f13832e0ae8e1269e
- Evidence CID: `QmP8yZ16UVMcrauDkS1vpE3i3CfAD6ad8MEJUr9WNRUXNf`
- Reward tx: `6A78BA85D39A62348F64D430C0597DE2DBE70258B15AE98FC005AD1F9457C655`
- Gateway used: (none / not fetched)
- Retrieved bytes SHA-256: `(not fetched)`
- Generated (UTC): 2026-07-06T01:54:11Z
- Tool: pft-evidence-anchor v1.0

## Checks

| Check | Result | Detail |
|---|---|---|
| C1_cid_present | PASS | CID present and well-formed: QmP8yZ16UVMcrauDkS1vpE3i3CfAD6ad8MEJUr9WNRUXNf |
| C2_retrievable | SKIP | --no-fetch: live retrieval skipped |
| C3_envelope_valid | SKIP | no bytes fetched; envelope not inspected |
| C4_anchored_onchain | PASS | reward-tx memo contains the CID and task_id (tx 6A78BA85D39A...) |

**2/4 checks passed.**

_Limitations: Gateway-trusted retrieval: content-addressing is validated by the public gateway, not independently re-derived by this tool (CIDs are IPFS CIDv1 dag-pb/UnixFS). Evidence is not decrypted; task quality is not judged._
