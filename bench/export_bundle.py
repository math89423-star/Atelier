#!/usr/bin/env python3
"""Atelier / director export-bundle end-to-end benchmark.

Read-only: calls GET /api/health and GET /api/v1/director/export-bundle.
Requires a running backend (default http://127.0.0.1:5001).

Usage:
  python3 bench/export_bundle.py --runs 20 --json bench/export_bundle_results.json
"""
import argparse
import hashlib
import io
import json
import statistics
import sys
import time
import urllib.request
import zipfile


def fetch(url, timeout=60):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def percentile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, round(p * (len(ordered) - 1))))
    return ordered[idx]


def one_export(base, episode):
    url = f"{base}/api/v1/director/export-bundle?episode_id={episode}"
    t0 = time.perf_counter()
    payload = fetch(url)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        names = zf.namelist()
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        file_hashes = {name: sha256(zf.read(name)) for name in names}
        verified = 0
        for entry in manifest.get("files", []):
            path = entry.get("path", "")
            if path not in file_hashes:
                continue
            data = zf.read(path)
            if len(data) == entry.get("bytes") and file_hashes[path] == entry.get("sha256"):
                verified += 1
    return {
        "elapsed_ms": elapsed_ms,
        "zip_bytes": len(payload),
        "names": names,
        "manifest": manifest,
        "file_hashes": file_hashes,
        "verified": verified,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:5001")
    parser.add_argument("--episode", default="EP-RAIN-01")
    parser.add_argument("--runs", type=int, default=20)
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--json", default="")
    args = parser.parse_args()

    health = json.loads(fetch(f"{args.base}/api/health"))["data"]
    for _ in range(args.warmup):
        one_export(args.base, args.episode)

    rows = [one_export(args.base, args.episode) for _ in range(args.runs)]
    times = [row["elapsed_ms"] for row in rows]
    last = rows[-1]

    # Two exports separated by >1s: manifest changes with package_id/time;
    # every other file should stay byte-identical.
    a = one_export(args.base, args.episode)
    time.sleep(1.1)
    b = one_export(args.base, args.episode)
    stable = [name for name in a["names"] if name in b["names"] and a["file_hashes"][name] == b["file_hashes"][name]]
    changed = [name for name in a["names"] if name not in b["names"] or a["file_hashes"][name] != b["file_hashes"][name]]

    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "base": args.base,
        "episode_id": args.episode,
        "python": sys.version.split()[0],
        "health": {
            "ok": health.get("ok"),
            "blueprints": len(health.get("blueprints", [])),
            "route_count": health.get("route_count"),
            "route_total": health.get("route_total"),
        },
        "runs": args.runs,
        "warmup": args.warmup,
        "elapsed_ms": {
            "p50": round(statistics.median(times), 2),
            "p95": round(percentile(times, 0.95), 2),
            "min": round(min(times), 2),
            "max": round(max(times), 2),
        },
        "bundle": {
            "files": len(last["names"]),
            "zip_bytes": last["zip_bytes"],
            "manifest_entries": len(last["manifest"].get("files", [])),
            "missing": len(last["manifest"].get("missing", [])),
            "verified_sha256": last["verified"],
        },
        "stable_files": {
            "stable": len(stable),
            "total": len(a["names"]),
            "changed": changed,
        },
        "package_ids": [a["manifest"].get("package_id"), b["manifest"].get("package_id")],
    }

    text = json.dumps(summary, ensure_ascii=False, indent=2)
    print(text)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")


if __name__ == "__main__":
    main()