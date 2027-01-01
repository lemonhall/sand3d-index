#!/usr/bin/env python3
"""Build the sand3d offline metadata index.

Downloads the light-weight metadata columns of the six Sandflow/sand3d-* datasets
(Parquet, CC BY 4.0) into raw/, then builds sand3d.db (SQLite + FTS5) and stats.json.
The program / render columns are never read into the index; only the model metadata
is stored.  Nothing in raw/ is needed at query time.

Usage:
    python tools/build_index.py                 # download (resumable) + build
    python tools/build_index.py --skip-download # rebuild from local raw/
    python tools/build_index.py --download-only

Requires Python 3.10+ and pyarrow + requests (for building). The generated CLI
needs only the Python standard library.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import io
import json
import os
import pathlib
import re
import sqlite3
import sys
import time
from collections import Counter
from datetime import datetime, timezone

import pyarrow.parquet as pq
import requests

HERE = pathlib.Path(__file__).resolve().parent.parent
RAW = HERE / "raw"
MANIFEST = RAW / "manifest.json"
DB = HERE / "sand3d.db"
STATS = HERE / "stats.json"

DATASETS = [
    "sand3d-objaverse",
    "sand3d-cad",
    "sand3d-articraft",
    "sand3d-simready",
    "sand3d-automate",
    "sand3d-nature",
]
SPLITS = ["train", "validation"]
BASE_COLUMNS = [
    "id", "source", "family", "split", "entry", "usda_path",
    "n_joints", "f_score", "source_license", "attribution",
    "sand3d_version", "usda_bytes", "usda_sha256",
]
EXTRA_COLUMNS = [
    "prompt", "domain", "subject", "style", "semantic_score", "triangles",
]
UA = "Mozilla/5.0 (sand3d-index-builder)"

SCHEMA = """
CREATE TABLE assets (
    id TEXT PRIMARY KEY,
    dataset TEXT NOT NULL,
    config TEXT NOT NULL,
    source TEXT,
    family TEXT,
    title TEXT,
    entry TEXT,
    prompt TEXT,
    domain TEXT,
    subject TEXT,
    style TEXT,
    split TEXT,
    row_index INTEGER,
    usda_path TEXT,
    usda_bytes INTEGER,
    usda_sha256 TEXT,
    n_joints INTEGER,
    f_score REAL,
    semantic_score REAL,
    triangles INTEGER,
    source_license TEXT,
    attribution TEXT,
    sand3d_version TEXT
);
CREATE VIRTUAL TABLE assets_fts USING fts5(
    id, title, family, entry, prompt, subject, style, domain,
    content='assets', content_rowid='rowid'
);
CREATE INDEX idx_assets_dataset ON assets(dataset);
CREATE INDEX idx_assets_family ON assets(family);
CREATE INDEX idx_assets_joints ON assets(n_joints);
CREATE INDEX idx_assets_usda_bytes ON assets(usda_bytes);
CREATE INDEX idx_assets_source_license ON assets(source_license);
"""


def log(*a):
    print(*a, flush=True)


def session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = UA
    return s


def api_datasets() -> dict:
    """Fetch dataset metadata + the default-config parquet URL lists."""
    s = session()
    out = {}
    for ds in DATASETS:
        info = s.get(f"https://huggingface.co/api/datasets/Sandflow/{ds}", timeout=60).json()
        parq = s.get(f"https://huggingface.co/api/datasets/Sandflow/{ds}/parquet", timeout=60).json()
        configs = {}
        for cfg, splits in parq.items():
            configs[cfg] = {}
            for split in SPLITS:
                configs[cfg][split] = []
                for i, url in enumerate(splits.get(split, [])):
                    h = s.head(url, allow_redirects=True, timeout=60)
                    h.raise_for_status()
                    configs[cfg][split].append({
                        "url": url,
                        "path": f"{ds}/{cfg}/{split}/{i:02d}.parquet",
                        "bytes": int(h.headers.get("Content-Length") or 0),
                    })
        out[ds] = {
            "id": ds,
            "lastModified": info.get("lastModified"),
            "usedStorage": info.get("usedStorage"),
            "configs": configs,
        }
        log("API", ds, {c: {sp: len(v[sp]) for sp in SPLITS} for c, v in configs.items()})
    return out


def download_one(item: dict) -> tuple[str, int]:
    url, rel, expected = item["url"], item["path"], item["bytes"]
    dest = RAW / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and (expected == 0 or dest.stat().st_size == expected):
        return rel, dest.stat().st_size
    for attempt in range(1, 4):
        try:
            tmp = dest.with_suffix(".part")
            with requests.get(url, stream=True, timeout=180, headers={"User-Agent": UA}) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1024 * 1024):
                        if chunk:
                            f.write(chunk)
            size = tmp.stat().st_size
            if expected and size != expected:
                raise IOError(f"size mismatch: got {size}, expected {expected}")
            os.replace(tmp, dest)
            return rel, size
        except Exception as exc:  # noqa: BLE001
            log("  retry", rel, attempt, type(exc).__name__, str(exc)[:120])
            time.sleep(2 * attempt)
    raise RuntimeError(f"failed to download {url}")


def download_all(manifest: dict, workers: int = 4) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    items = []
    for ds, info in manifest["datasets"].items():
        for cfg, splits in info["configs"].items():
            for split in SPLITS:
                items.extend(splits.get(split, []))
    log(f"downloading {len(items)} parquet files ({sum(i['bytes'] for i in items) / 1e6:.0f} MB) ...")
    t0 = time.time()
    done = 0
    with futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for rel, size in ex.map(download_one, items):
            done += 1
            if done % 5 == 0 or done == len(items):
                log(f"  {done}/{len(items)} {rel} {size / 1e6:.1f} MB  ({time.time() - t0:.0f}s)")
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log("manifest ->", MANIFEST)


def str_or_none(v):
    return None if v is None else str(v)


def derive_title(ds: str, id_: str, attribution, entry, subject, family) -> str:
    if attribution:
        m = re.match(r'^"(.+?)" by ', attribution)
        if m:
            return m.group(1)
        m = re.search(r'assets: "(.+?)" by ', attribution)
        if m:
            return m.group(1)
    if ds == "sand3d-nature" and subject:
        return str(subject).replace("-", " ")
    for cand in (entry, subject, family):
        if cand and not re.fullmatch(r"\d+(\.\d+)?", str(cand)):
            return str(cand).replace("_", " ")
    return id_


def build(manifest: dict) -> None:
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    con.execute("PRAGMA temp_store=MEMORY")
    con.executescript(SCHEMA)
    cols = [
        "id", "dataset", "config", "source", "family", "title", "entry",
        "prompt", "domain", "subject", "style", "split", "row_index", "usda_path",
        "usda_bytes", "usda_sha256", "n_joints", "f_score",
        "semantic_score", "triangles", "source_license",
        "attribution", "sand3d_version",
    ]
    insert_sql = f"INSERT INTO assets ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})"
    total = 0
    per_ds = Counter()
    con.execute("BEGIN")
    for ds, info in manifest["datasets"].items():
        for cfg, splits in info["configs"].items():
            for split in SPLITS:
                offset = 0
                for f in splits.get(split, []):
                    path = RAW / f["path"]
                    pf = pq.ParquetFile(path)
                    names = pf.schema_arrow.names
                    read_cols = [c for c in BASE_COLUMNS + EXTRA_COLUMNS if c in names]
                    tab = pf.read(columns=read_cols)
                    n = tab.num_rows
                    data = {c: tab[c].to_pylist() for c in read_cols}
                    rows = []
                    for i in range(n):
                        g = lambda c: data[c][i] if c in data else None  # noqa: E731
                        id_ = g("id")
                        if not id_:
                            continue
                        title = derive_title(ds, id_, g("attribution"), g("entry"), g("subject"), g("family"))
                        rows.append((
                            id_, ds, cfg, str_or_none(g("source")),
                            str_or_none(g("family")), title, str_or_none(g("entry")),
                            str_or_none(g("prompt")), str_or_none(g("domain")), str_or_none(g("subject")),
                            str_or_none(g("style")), str_or_none(g("split")) or split, offset + i,
                            str_or_none(g("usda_path")), g("usda_bytes"), str_or_none(g("usda_sha256")),
                            g("n_joints"), g("f_score"),
                            g("semantic_score"), g("triangles"),
                            str_or_none(g("source_license")),
                            str_or_none(g("attribution")),
                            str_or_none(g("sand3d_version")),
                        ))
                    con.executemany(insert_sql, rows)
                    total += len(rows)
                    per_ds[ds] += len(rows)
                    offset += n
                    log(f"  {ds}/{cfg}/{split}/{f['path'].split('/')[-1]}: {n} rows (total {total})")
    con.commit()
    log("building FTS5 index ...")
    con.execute("INSERT INTO assets_fts(assets_fts) VALUES('rebuild')")
    con.execute("INSERT INTO assets_fts(assets_fts) VALUES('optimize')")
    con.commit()
    con.close()
    log("rows:", total, dict(per_ds))


def write_stats(manifest: dict) -> None:
    con = sqlite3.connect(DB)
    con.execute("PRAGMA temp_store=MEMORY")
    cur = con.cursor()
    total = cur.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
    by_ds = cur.execute(
        "SELECT dataset, COUNT(*), SUM(CASE WHEN n_joints>0 THEN 1 ELSE 0 END), "
        "COALESCE(SUM(usda_bytes),0), COALESCE(SUM(n_joints),0) FROM assets GROUP BY dataset ORDER BY dataset"
    ).fetchall()
    lic = cur.execute(
        "SELECT COALESCE(source_license,'(none)'), COUNT(*) FROM assets GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    fam = cur.execute(
        "SELECT family, COUNT(*) FROM assets WHERE family IS NOT NULL AND family<>'' "
        "GROUP BY family ORDER BY 2 DESC LIMIT 40"
    ).fetchall()
    fts_rows = cur.execute("SELECT COUNT(*) FROM assets_fts").fetchone()[0]
    stats = {
        "name": "sand3d offline index",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "https://github.com/Sandflow-ai/sand3d + Hugging Face Sandflow/sand3d-* datasets",
        "totals": {
            "objects": total,
            "articulated": sum(r[2] for r in by_ds),
            "joints": sum(r[4] for r in by_ds),
            "usda_bytes": sum(r[3] for r in by_ds),
        },
        "by_dataset": [
            {"dataset": r[0], "objects": r[1], "articulated": r[2], "usda_bytes": r[3], "joints": r[4]}
            for r in by_ds
        ],
        "source_licenses": {r[0]: r[1] for r in lic},
        "families_top": [{"family": r[0], "count": r[1]} for r in fam],
        "db_bytes": DB.stat().st_size,
        "fts_rows": fts_rows,
        "datasets": {
            ds: {
                "lastModified": info.get("lastModified"),
                "usedStorage": info.get("usedStorage"),
                "configs": {
                    cfg: {
                        split: [{"path": f["path"], "bytes": f["bytes"], "url": f["url"]} for f in fs]
                        for split, fs in splits.items()
                    }
                    for cfg, splits in info["configs"].items()
                },
            }
            for ds, info in manifest["datasets"].items()
        },
    }
    STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log("stats ->", STATS)
    log("totals:", stats["totals"])
    log("by dataset:", [(r[0], r[1], r[2]) for r in by_ds])
    con.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-download", action="store_true")
    ap.add_argument("--download-only", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    if args.skip_download and MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    else:
        manifest = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "datasets": api_datasets()}
        download_all(manifest, args.workers)
    if args.download_only:
        return 0
    build(manifest)
    write_stats(manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
