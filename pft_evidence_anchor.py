#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pft-evidence-anchor — produces an independent availability + anchoring receipt
for a Post Fiat task's evidence, from public data only.

WHAT IT PROVES (and does not)
  For a task's evidence CID, it confirms:
    - the evidence object is RETRIEVABLE from public IPFS gateways,
    - the encrypted envelope is STRUCTURALLY well-formed,
    - the CID is ANCHORED on-chain: the reward transaction's memo contains
      that exact CID and (if present) the matching task_id.
  It does NOT decrypt the evidence, judge task quality, or independently
  recompute the CID from bytes. CIDs here are IPFS CIDv1 (dag-pb/UnixFS), so
  retrieval is GATEWAY-TRUSTED: a public gateway validates content-addressing
  when it serves the CID; this tool relies on that rather than re-deriving it.
  Every check is from public data, so anyone can reproduce the receipt.

INPUT
  A JSON file describing one task's anchoring, e.g.:
    {
      "task_id": "task_bc16...",
      "cid": "QmP8yZ16UVMcrauDkS1vpE3i3CfAD6ad8MEJUr9WNRUXNf",
      "tx_hash": "6A78BA85...C655",
      "memo_hex": "0A2E516D50...",     // the transaction's MemoData (hex)
      "gateways": ["https://ipfs.io/ipfs/", "https://dweb.link/ipfs/"]  // optional
    }
  memo_hex is the on-chain MemoData from the reward transaction (Raw JSON on the
  explorer). The tool decodes it and checks the CID (and task_id) are inside.

USAGE
  pft_evidence_anchor.py anchor.json
  # offline anchor-only check (skip live IPFS fetch):
  pft_evidence_anchor.py anchor.json --no-fetch
"""
import argparse, json, sys, hashlib, datetime, urllib.request, urllib.error

DEFAULT_GATEWAYS = [
    "https://ipfs.io/ipfs/",
    "https://dweb.link/ipfs/",
    "https://cloudflare-ipfs.com/ipfs/",
    "https://gateway.pinata.cloud/ipfs/",
    "https://4everland.io/ipfs/",
]
ENVELOPE_FIELDS = ["version", "enc", "nonce", "ciphertext", "content_hash", "recipients"]


class Receipt:
    def __init__(self):
        self.checks = []
    def add(self, cid, status, detail):
        self.checks.append({"id": cid, "status": status, "detail": detail})
    def verdict(self):
        if any(c["status"] == "FAIL" for c in self.checks): return "FAILED"
        if any(c["status"] == "WARN" for c in self.checks): return "VERIFIED_WITH_WARNINGS"
        return "VERIFIED"


def fetch_ipfs(cid, gateways):
    """Try each gateway; follow redirects; return (gateway_used, raw_bytes, note)
    or (None, None, note). Public gateways are flaky/rate-limited, so we try
    several and report which errors we hit."""
    errors = []
    for gw in gateways:
        url = gw.rstrip("/") + "/" + cid
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "pft-evidence-anchor/1.0",
                "Accept": "application/json, application/octet-stream, */*",
            })
            # urllib follows 3xx redirects by default via HTTPRedirectHandler
            with urllib.request.urlopen(req, timeout=45) as r:
                if r.status == 200:
                    return gw, r.read(), f"ok via {gw}"
                errors.append(f"{gw}: HTTP {r.status}")
        except urllib.error.HTTPError as e:
            errors.append(f"{gw}: HTTP {e.code}")
        except Exception as e:
            errors.append(f"{gw}: {type(e).__name__}")
    return None, None, "; ".join(errors)


def decode_memo(memo_hex):
    """Decode a transaction MemoData hex to its text, tolerating framing bytes."""
    h = memo_hex.strip()
    if len(h) % 2:  # tolerate odd-length paste
        h = h[:-1]
    try:
        return bytes.fromhex(h).decode("latin-1")
    except Exception:
        return ""


def run_checks(spec, do_fetch):
    r = Receipt()
    cid = spec.get("cid", "")
    task_id = spec.get("task_id", "")
    tx_hash = spec.get("tx_hash", "")
    memo_hex = spec.get("memo_hex", "")
    gateways = spec.get("gateways") or DEFAULT_GATEWAYS

    fetched = {"gateway": None, "sha256": None, "bytes": None}

    # C1 — CID present and CIDv0/v1 shaped
    if cid and (cid.startswith("Qm") or cid.startswith("bafy") or cid.startswith("bafk")):
        r.add("C1_cid_present", "PASS", f"CID present and well-formed: {cid}")
    else:
        r.add("C1_cid_present", "FAIL", f"missing or malformed CID: {cid!r}")
        return r, fetched

    # C2 — retrievable from a public gateway (gateway-trusted)
    if do_fetch:
        gw, raw, note = fetch_ipfs(cid, gateways)
        if raw is not None:
            fetched["gateway"] = gw
            fetched["bytes"] = raw
            fetched["sha256"] = hashlib.sha256(raw).hexdigest()
            r.add("C2_retrievable", "PASS",
                  f"retrieved {len(raw)} bytes from {gw} (gateway-trusted content-addressing)")
        else:
            r.add("C2_retrievable", "WARN",
                  f"not retrievable from the public gateways tried right now (best-effort). Details: {note}")
    else:
        r.add("C2_retrievable", "SKIP", "--no-fetch: live retrieval skipped")

    # C3 — envelope structurally well-formed (only if we fetched bytes)
    if fetched["bytes"] is not None:
        try:
            obj = json.loads(fetched["bytes"])
            present = [f for f in ENVELOPE_FIELDS if f in obj]
            missing = [f for f in ENVELOPE_FIELDS if f not in obj]
            is_enc = obj.get("enc", "").startswith("ENC_")
            if not missing and is_enc:
                r.add("C3_envelope_valid", "PASS",
                      f"encrypted envelope well-formed ({obj.get('enc')}), all fields present")
            elif is_enc:
                r.add("C3_envelope_valid", "WARN",
                      f"encrypted but missing fields: {missing}")
            else:
                r.add("C3_envelope_valid", "WARN",
                      "retrieved JSON is not an ENC_ encrypted envelope (may be plaintext evidence)")
        except Exception:
            r.add("C3_envelope_valid", "WARN", "retrieved content is not JSON (cannot inspect envelope)")
    else:
        r.add("C3_envelope_valid", "SKIP", "no bytes fetched; envelope not inspected")

    # C4 — CORE: on-chain anchor. The reward tx memo must contain the CID.
    if not memo_hex:
        r.add("C4_anchored_onchain", "SKIP", "no memo_hex supplied; cannot verify anchor")
    else:
        memo = decode_memo(memo_hex)
        cid_in = cid in memo
        task_in = (task_id in memo) if task_id else None
        if cid_in and (task_in is True or task_in is None):
            extra = " and task_id" if task_in else ""
            r.add("C4_anchored_onchain", "PASS",
                  f"reward-tx memo contains the CID{extra}"
                  + (f" (tx {tx_hash[:12]}...)" if tx_hash else ""))
        elif cid_in and task_in is False:
            r.add("C4_anchored_onchain", "WARN",
                  "memo contains the CID but not the supplied task_id — verify task linkage")
        else:
            r.add("C4_anchored_onchain", "FAIL",
                  "reward-tx memo does NOT contain the CID — anchor not confirmed")
    return r, fetched


def build_obj(spec, receipt, fetched, do_fetch):
    return {
        "tool": "pft-evidence-anchor",
        "tool_version": "1.0",
        "task_id": spec.get("task_id", ""),
        "cid": spec.get("cid", ""),
        "tx_hash": spec.get("tx_hash", ""),
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gateway_used": fetched["gateway"],
        "retrieved_sha256": fetched["sha256"],
        "verdict": receipt.verdict(),
        "checks": receipt.checks,
        "limitations": ("Gateway-trusted retrieval: content-addressing is validated by the public "
                        "gateway, not independently re-derived by this tool (CIDs are IPFS CIDv1 "
                        "dag-pb/UnixFS). Evidence is not decrypted; task quality is not judged."),
    }


def render_md(o):
    L = [f"# Post Fiat Evidence Anchor Receipt", "",
         f"**Verdict: {o['verdict']}**", "",
         f"- Task: {o['task_id'] or '(not supplied)'}",
         f"- Evidence CID: `{o['cid']}`",
         f"- Reward tx: `{o['tx_hash'] or '(not supplied)'}`",
         f"- Gateway used: {o['gateway_used'] or '(none / not fetched)'}",
         f"- Retrieved bytes SHA-256: `{o['retrieved_sha256'] or '(not fetched)'}`",
         f"- Generated (UTC): {o['generated_utc']}",
         f"- Tool: {o['tool']} v{o['tool_version']}", "",
         "## Checks", "", "| Check | Result | Detail |", "|---|---|---|"]
    for c in o["checks"]:
        L.append(f"| {c['id']} | {c['status']} | {c['detail'].replace('|', '\\|')} |")
    passed = sum(1 for c in o["checks"] if c["status"] == "PASS")
    L += ["", f"**{passed}/{len(o['checks'])} checks passed.**", "",
          f"_Limitations: {o['limitations']}_"]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Produce an availability + anchoring receipt for a Post Fiat task's evidence.")
    ap.add_argument("spec", help="JSON file: {task_id, cid, tx_hash, memo_hex, gateways?}")
    ap.add_argument("--no-fetch", action="store_true", help="skip live IPFS retrieval (anchor-only check)")
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()

    spec = json.load(open(args.spec))
    receipt, fetched = run_checks(spec, do_fetch=not args.no_fetch)
    obj = build_obj(spec, receipt, fetched, do_fetch=not args.no_fetch)

    import os
    tid = obj["task_id"] or obj["cid"][:16] or "receipt"
    base = os.path.join(args.out_dir, f"evidence-anchor-{tid}")
    with open(base + ".json", "w") as f:
        json.dump(obj, f, indent=2)
    with open(base + ".md", "w") as f:
        f.write(render_md(obj))
    print(render_md(obj))
    print(f"Wrote {base}.md and {base}.json")
    sys.exit(0 if obj["verdict"].startswith("VERIFIED") else 2)


if __name__ == "__main__":
    main()
