# Post Fiat Evidence Anchor Receipt

**Verdict: VERIFIED**

- Task: task_bc1648283985337f13832e0ae8e1269e
- Evidence CID: `QmP8yZ16UVMcrauDkS1vpE3i3CfAD6ad8MEJUr9WNRUXNf`
- Reward tx: `6A78BA85D39A62348F64D430C0597DE2DBE70258B15AE98FC005AD1F9457C655`
- Gateway used: https://ipfs.io/ipfs/
- Retrieved bytes SHA-256: `182caf0290ac8bf1a24ff92e51b972400106fa4dc9c9fc8f36acb5cc87d05861`
- Generated (UTC): 2026-07-06T02:10:52Z
- Tool: pft-evidence-anchor v1.0

## Checks

| Check | Result | Detail |
|---|---|---|
| C1_cid_present | PASS | CID present and well-formed: QmP8yZ16UVMcrauDkS1vpE3i3CfAD6ad8MEJUr9WNRUXNf |
| C2_retrievable | PASS | retrieved 123203 bytes from https://ipfs.io/ipfs/ (gateway-trusted content-addressing) |
| C3_envelope_valid | PASS | encrypted envelope well-formed (ENC_X25519_XCHACHA20P1305), all fields present |
| C4_anchored_onchain | PASS | reward-tx memo contains the CID and task_id (tx 6A78BA85D39A...) |

**4/4 checks passed.**

_Limitations: Gateway-trusted retrieval: content-addressing is validated by the public gateway, not independently re-derived by this tool (CIDs are IPFS CIDv1 dag-pb/UnixFS). Evidence is not decrypted; task quality is not judged._
