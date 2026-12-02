#!/usr/bin/env python3
"""Tiny eval harness for the extraction prompt.

Usage:
  python scripts/evaluate.py --predictions preds.json   # score saved predictions
  python scripts/evaluate.py --run                      # call Gemini, then score

preds.json format: {"m1": [ {record}, ... ], "m4": [], ...}
Needs GEMINI_API_KEY (and optionally GEMINI_MODEL) for --run. Stdlib only.
"""
import argparse, json, os, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["project", "chainage", "borehole_id", "borehole_note",
          "depth_from_m", "depth_to_m", "status"]


def load_system_prompt():
    md = (ROOT / "prompts" / "extraction-prompt.md").read_text()
    m = re.search(r"## System message\s+```\n(.*?)\n```", md, re.S)
    if not m:
        sys.exit("Could not find system prompt in prompts/extraction-prompt.md")
    return m.group(1)


def call_gemini(system_prompt, text):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("Set GEMINI_API_KEY to use --run")
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {"temperature": 0.1},
    }
    req = urllib.request.Request(
        url, json.dumps(body).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    raw = data["candidates"][0]["content"]["parts"][0]["text"]
    raw = re.sub(r"```json|```", "", raw).strip()
    try:
        return json.loads(raw).get("records", [])
    except json.JSONDecodeError:
        return None


def norm(v):
    return "" if v is None else str(v).strip().lower()


def match(pred, exp):
    return {f: norm(pred.get(f)) == norm(exp.get(f)) for f in FIELDS}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions")
    ap.add_argument("--run", action="store_true")
    args = ap.parse_args()

    msgs = json.loads((ROOT / "samples" / "sample-messages.json").read_text())
    expected = json.loads((ROOT / "samples" / "expected-output.json").read_text())

    if args.run:
        sp = load_system_prompt()
        preds = {m["id"]: call_gemini(sp, m["text"]) for m in msgs}
        (ROOT / "samples" / "last-predictions.json").write_text(json.dumps(preds, indent=2))
    elif args.predictions:
        preds = json.loads(Path(args.predictions).read_text())
    else:
        ap.error("pass --predictions FILE or --run")

    field_hits = {f: 0 for f in FIELDS}
    field_total = 0
    count_ok = 0
    for m in msgs:
        mid = m["id"]
        exp, got = expected[mid], preds.get(mid)
        if got is None:
            print(f"[{mid}] FAIL  invalid JSON from model")
            continue
        ok_count = len(exp) == len(got)
        count_ok += ok_count
        for e, g in zip(exp, got):
            for f, hit in match(g, e).items():
                field_hits[f] += hit
            field_total += 1
        print(f"[{mid}] records expected={len(exp)} got={len(got)} {'OK' if ok_count else 'MISMATCH'}")

    print(f"\nRecord-count accuracy: {count_ok}/{len(msgs)}")
    if field_total:
        print("Per-field accuracy (on aligned records):")
        for f in FIELDS:
            print(f"  {f:<14} {field_hits[f]}/{field_total}")


if __name__ == "__main__":
    main()
