#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_tests.py — proves the anchor verifier catches problems. Uses --no-fetch so
tests run offline (no gateway needed); the on-chain anchor logic is what's tested.

    python3 tests/run_tests.py
"""
import json, os, subprocess, sys, tempfile, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(ROOT, "pft_evidence_anchor.py")

# spec path -> (expected verdict, check that must FAIL or None)
CASES = {
    "../examples/task_bc16-anchor.json":  ("VERIFIED", None),          # real anchored evidence
    "broken-anchor-mismatch.json":        ("FAILED", "C4_anchored_onchain"),
    "broken-bad-cid.json":                ("FAILED", "C1_cid_present"),
}

def run(rel):
    path = os.path.join(HERE, rel)
    outdir = tempfile.mkdtemp()
    subprocess.run([sys.executable, TOOL, path, "--no-fetch", "--out-dir", outdir],
                   capture_output=True, text=True)
    files = glob.glob(os.path.join(outdir, "evidence-anchor-*.json"))
    return json.load(open(files[0])) if files else None

def main():
    passed = 0
    for rel, (want_v, want_fail) in CASES.items():
        obj = run(rel)
        v = obj["verdict"]
        checks = {c["id"]: c["status"] for c in obj["checks"]}
        ok = v == want_v
        d = f"verdict={v}"
        if want_fail:
            ok = ok and checks.get(want_fail) == "FAIL"
            d += f", {want_fail}={checks.get(want_fail)}"
        print(f"[{'PASS' if ok else 'XXXX'}] {rel.split('/')[-1]:32} expect {want_v:12} | {d}")
        passed += ok
    print(f"\n{passed}/{len(CASES)} cases behaved as expected.")
    sys.exit(0 if passed == len(CASES) else 1)

if __name__ == "__main__":
    main()
