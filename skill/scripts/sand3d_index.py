#!/usr/bin/env python3
"""Search the offline sand3d index (116k code-built 3D models, metadata only).

Index lookup: $SAND3D_INDEX_DB > ./sand3d.db > <repo>/sand3d.db.
Audio/model files are NOT bundled: `get` downloads one USD file from Hugging Face;
`program` fetches one object's Python source via the Hugging Face datasets-server.

Examples:
  sand3d_index.py stats
  sand3d_index.py search "washing machine" --limit 5
  sand3d_index.py search 椅子 --with-joints
  sand3d_index.py search lamp --source-license CC-BY --max-usda-mb 5
  sand3d_index.py show simready-measurement_ruler_speedsquare_a02
  sand3d_index.py get simready-measurement_ruler_speedsquare_a02 --dest sand3d-downloads
  sand3d_index.py program simready-measurement_ruler_speedsquare_a02 --dest sand3d-downloads
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request

ALIASES = [
    ("椅子", ["chair"]), ("座椅", ["chair", "seat"]), ("桌子", ["table", "desk"]), ("桌", ["table", "desk"]),
    ("沙发", ["sofa", "couch"]), ("床", ["bed"]), ("柜子", ["cabinet", "cupboard", "locker"]), ("柜", ["cabinet", "cupboard"]),
    ("架子", ["shelf", "rack"]), ("货架", ["shelf", "rack"]), ("置物架", ["shelf", "rack"]),
    ("灯", ["lamp", "light", "lighting", "lantern"]), ("台灯", ["lamp"]), ("照明", ["lighting", "light"]),
    ("瓶子", ["bottle"]), ("杯", ["cup", "mug"]), ("碗", ["bowl"]), ("盘子", ["plate", "dish"]), ("餐具", ["tableware", "dish"]),
    ("锅", ["pot", "pan"]), ("电器", ["electronics", "appliance"]), ("电子", ["electronics"]),
    ("手机", ["phone", "smartphone"]), ("电脑", ["computer", "laptop"]), ("相机", ["camera"]), ("耳机", ["headphone"]),
    ("风扇", ["fan"]), ("洗衣机", ["washing machine", "washer"]), ("冰箱", ["fridge", "refrigerator"]),
    ("微波炉", ["microwave"]), ("烤箱", ["oven"]),
    ("汽车", ["car", "vehicle", "automobile"]), ("飞机", ["aircraft", "airplane", "plane"]), ("船", ["boat", "ship"]),
    ("自行车", ["bicycle", "bike"]), ("摩托车", ["motorcycle"]),
    ("工具", ["tool"]), ("扳手", ["wrench", "spanner"]), ("螺丝刀", ["screwdriver"]), ("锤子", ["hammer"]),
    ("钳子", ["pliers"]), ("电钻", ["drill"]), ("机械", ["machine", "mechanical", "machinery"]),
    ("齿轮", ["gear"]), ("轴承", ["bearing"]), ("支架", ["bracket", "stand", "mount"]),
    ("门", ["door"]), ("窗", ["window"]), ("楼梯", ["stairs", "stair"]), ("围栏", ["fence"]), ("栅栏", ["fence"]),
    ("玩具", ["toy"]), ("食物", ["food"]), ("食品", ["food"]), ("水果", ["fruit"]), ("蔬菜", ["vegetable"]),
    ("植物", ["plant", "plants", "tree", "flower", "grass"]), ("树", ["tree"]), ("花", ["flower"]), ("草", ["grass"]),
    ("蘑菇", ["mushroom"]), ("仙人掌", ["cactus"]), ("岩石", ["rock", "stone", "boulder"]), ("石头", ["rock", "stone"]),
    ("珊瑚", ["coral"]), ("动物", ["animal"]), ("鸟", ["bird"]), ("鱼", ["fish"]), ("家具", ["furniture"]),
    ("包装", ["packaging"]), ("盒子", ["box", "box"]), ("容器", ["container"]), ("运动", ["sports equipment", "sport"]),
    ("可动", ["articulated"]), ("活动", ["articulated"]), ("铰接", ["articulated"]), ("关节", ["joint"]),
    ("车辆", ["vehicle"]), ("工业", ["machine or industrial", "industrial"]),
]
STOPWORDS = {"a", "an", "the", "and", "or", "for", "to", "of", "in", "on", "with", "at", "by", "is", "it"}


def find_db() -> pathlib.Path:
    env = os.environ.get("SAND3D_INDEX_DB")
    if env:
        return pathlib.Path(env)
    here = pathlib.Path(__file__).resolve()
    cands = [
        pathlib.Path.cwd() / "sand3d.db",
        here.parent / "sand3d.db",
        here.parents[2] / "sand3d.db" if len(here.parents) > 2 else here.parent / "sand3d.db",
    ]
    for c in cands:
        if c.is_file():
            return c
    return cands[0]


def open_db() -> tuple[sqlite3.Connection, pathlib.Path]:
    db = find_db()
    if not db.is_file():
        raise SystemExit(
            f"sand3d index not found: {db}\n"
            "Set SAND3D_INDEX_DB, run from the repository root, or rebuild: python tools/build_index.py"
        )
    con = sqlite3.connect(str(db))
    con.row_factory = sqlite3.Row
    return con, db


def expand_query(q: str) -> list[str]:
    ql = (q or "").lower()
    terms: list[str] = []
    for zh, ens in ALIASES:
        if zh in ql:
            for e in ens:
                for t in re.findall(r"[a-z0-9]+", e.lower()):
                    terms.append(t)
    for t in re.findall(r"[a-z0-9]+", ql):
        if len(t) >= 2 and t not in STOPWORDS:
            terms.append(t)
    out, seen = [], set()
    for t in terms:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def hf_dataset_url(dataset: str) -> str:
    return f"https://huggingface.co/datasets/Sandflow/{dataset}"


def usda_url(dataset: str, usda_path: str) -> str:
    return f"{hf_dataset_url(dataset)}/resolve/main/{urllib.parse.quote(usda_path, safe='/')}"


def base_row_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["usda_url"] = usda_url(d["dataset"], d["usda_path"])
    return d


def row_dict(root: dict) -> dict:
    return base_row_dict(root)


def _where_filters(args: argparse.Namespace, sql: str, params: list) -> tuple[str, list]:
    if getattr(args, "dataset", None):
        sql += " AND a.dataset LIKE ?"
        params.append("%" + args.dataset + "%")
    if getattr(args, "source", None):
        sql += " AND a.source LIKE ?"
        params.append("%" + args.source + "%")
    if getattr(args, "family", None):
        sql += " AND a.family LIKE ?"
        params.append("%" + args.family + "%")
    if getattr(args, "source_license", None):
        sql += " AND lower(a.source_license) LIKE lower(?)"
        params.append("%" + args.source_license + "%")
    if getattr(args, "with_joints", False):
        sql += " AND a.n_joints > 0"
    if getattr(args, "min_joints", None) is not None:
        sql += " AND a.n_joints >= ?"
        params.append(args.min_joints)
    if getattr(args, "min_fscore", None) is not None:
        sql += " AND a.f_score >= ?"
        params.append(args.min_fscore)
    if getattr(args, "max_usda_mb", None) is not None:
        sql += " AND a.usda_bytes <= ?"
        params.append(args.max_usda_mb * 1_000_000)
    if getattr(args, "max_program_mb", None) is not None:
        sql += " AND a.usda_bytes <= ?"
        params.append(args.max_program_mb * 1_000_000)
    return sql, params


def _search_sql(con: sqlite3.Connection, args: argparse.Namespace) -> tuple[list[dict], int]:
    q = args.query or ""
    has_filter = any([
        getattr(args, "dataset", None), getattr(args, "source", None), getattr(args, "family", None),
        getattr(args, "source_license", None), getattr(args, "with_joints", False),
        getattr(args, "min_joints", None) is not None, getattr(args, "min_fscore", None) is not None,
        getattr(args, "max_usda_mb", None) is not None, getattr(args, "max_program_mb", None) is not None,
    ])
    if not q and not has_filter:
        print("Give a query, or a filter such as --dataset/--family/--with-joints/--source-license.", file=sys.stderr)
        return [], 2
    terms = expand_query(q)
    params: list = []
    if terms:
        fts_q = " OR ".join(t + "*" for t in terms)
        sql = "SELECT a.* FROM assets_fts JOIN assets a ON a.rowid = assets_fts.rowid WHERE assets_fts MATCH ?"
        params.append(fts_q)
        sql, params = _where_filters(args, sql, params)
        order = " ORDER BY bm25(assets_fts)"
    elif q:
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        fields = ["id", "title", "family", "entry", "prompt", "attribution", "subject", "style", "domain"]
        sql = "SELECT a.* FROM assets a WHERE (" + " OR ".join(f"a.{f} LIKE ? ESCAPE '\\'" for f in fields) + ")"
        params += [like] * len(fields)
        sql, params = _where_filters(args, sql, params)
        order = " ORDER BY a.dataset, a.id"
    else:
        sql = "SELECT a.* FROM assets a WHERE 1=1"
        sql, params = _where_filters(args, sql, params)
        order = " ORDER BY a.dataset, a.id"
    limit = 100000 if args.limit is not None and args.limit <= 0 else (args.limit or 15)
    sql += order + " LIMIT ?"
    params.append(limit)
    try:
        rows = con.execute(sql, params).fetchall()
    except sqlite3.Error as exc:
        print(f"Search failed: {exc}", file=sys.stderr)
        return [], 1
    return [dict(r) for r in rows], 0


def _size_text(n) -> str:
    if n is None:
        return "?"
    mb = n / 1_000_000
    return f"{mb:.1f} MB" if mb < 1000 else f"{mb / 1000:.2f} GB"


def cmd_search(args: argparse.Namespace) -> int:
    con, _ = open_db()
    rows, rc = _search_sql(con, args)
    if rc:
        return rc
    if args.json:
        print(json.dumps([base_row_dict(r) for r in rows], ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print("没有结果。试试英文关键词、换一个 --dataset，或放宽 --family/--min-fscore 等过滤条件。")
        return 0
    for i, r in enumerate(rows, 1):
        title = r.get("title") or r.get("id")
        print(f"{i}. {r['id']}  [{r['dataset']}]  {title}")
        fam = r.get("family") or r.get("domain") or "-"
        extra = []
        if r.get("family"):
            extra.append(f"family: {r['family']}")
        if r.get("style"):
            extra.append(f"style: {r['style']}")
        extra.append(f"joints: {r.get('n_joints') if r.get('n_joints') is not None else '?'}")
        extra.append(f"USD: {_size_text(r.get('usda_bytes'))}")
        if r.get("source_license"):
            extra.append(f"source license: {r['source_license']}")
        if r.get("f_score") is not None:
            extra.append(f"f_score: {r['f_score']:.3f}")
        if r.get("semantic_score") is not None:
            extra.append(f"semantic: {r['semantic_score']:.2f}")
        print("   " + " · ".join(extra))
        if r.get("prompt"):
            print("   prompt: " + " ".join(str(r["prompt"]).split())[:220])
    return 0


def _get_record(con: sqlite3.Connection, id_: str) -> dict | None:
    row = con.execute("SELECT * FROM assets WHERE id = ?", (id_,)).fetchone()
    if row is None:
        # allow lowercase / partial dataset:id lookups
        row = con.execute("SELECT * FROM assets WHERE id LIKE ? LIMIT 1", (id_ + "%",)).fetchone()
    return dict(row) if row else None


def cmd_show(args: argparse.Namespace) -> int:
    con, _ = open_db()
    r = _get_record(con, args.id)
    if r is None:
        print(f"Not found: {args.id}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(base_row_dict(r), ensure_ascii=False, indent=2))
        return 0
    print(f"{r['id']} — {r.get('title') or ''}")
    print(f"dataset: {r['dataset']} · config: {r.get('config')} · split: {r.get('split')} · row: {r.get('row_index')} · source: {r.get('source') or '?'}")
    print(f"family: {r.get('family') or '-'} · entry: {r.get('entry') or '-'} · style: {r.get('style') or '-'}")
    if r.get("subject"):
        print(f"subject: {r['subject']} · domain: {r.get('domain') or '-'}")
    if r.get("prompt"):
        print(f"prompt: {r['prompt']}")
    print(f"joints: {r.get('n_joints')} · f_score: {r.get('f_score')} · semantic_score: {r.get('semantic_score')} · triangles: {r.get('triangles')}")
    print(f"USD: {r.get('usda_path')} · {_size_text(r.get('usda_bytes'))}")
    print(f"license (sand3d dataset): CC-BY-4.0 (constant) · source license: {r.get('source_license') or '-'}")
    if r.get("attribution"):
        print(f"attribution: {r['attribution']}")
    print(f"usda_url: {usda_url(r['dataset'], r['usda_path'])}")
    print(f"hf_dataset: {hf_dataset_url(r['dataset'])}")
    print(f"get:    python skill/scripts/sand3d_index.py get {r['id']} --dest sand3d-downloads")
    print(f"program: python skill/scripts/sand3d_index.py program {r['id']} --dest sand3d-downloads")
    return 0


def _download(url: str, dest: pathlib.Path, sha256: str | None = None) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "sand3d-index-cli"})
    h = hashlib.sha256()
    n = 0
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            n += len(chunk)
    if sha256 and h.hexdigest().lower() != sha256.lower():
        raise SystemExit(f"sha256 mismatch for {dest}: got {h.hexdigest()}, expected {sha256}")
    return n


def cmd_get(args: argparse.Namespace) -> int:
    con, _ = open_db()
    r = _get_record(con, args.id)
    if r is None:
        print(f"Not found: {args.id}", file=sys.stderr)
        return 2
    url = usda_url(r["dataset"], r["usda_path"])
    if args.dry_run:
        print(url)
        return 0
    default_dest = os.environ.get("SAND3D_DEST") or str(pathlib.Path.cwd() / "sand3d-downloads")
    dest_dir = pathlib.Path(args.dest) if args.dest else pathlib.Path(default_dest)
    dest_dir.mkdir(parents=True, exist_ok=True)
    name = args.name or pathlib.PurePosixPath(r["usda_path"]).name
    dst = dest_dir / name
    if dst.exists() and not args.force:
        print(f"already exists: {dst} (use --force)", file=sys.stderr)
        return 1
    print(f"downloading {url}", file=sys.stderr)
    try:
        n = _download(url, dst, r.get("usda_sha256"))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"download failed: {exc}", file=sys.stderr)
        return 1
    print(f"saved {dst} ({n} bytes; sha256 verified)")
    return 0


def _fetch_row(dataset: str, config: str, split: str, row_index: int) -> dict:
    q = urllib.parse.urlencode({
        "dataset": f"Sandflow/{dataset}",
        "config": config,
        "split": split,
        "offset": int(row_index),
        "length": 1,
    })
    url = "https://datasets-server.huggingface.co/rows?" + q
    req = urllib.request.Request(url, headers={"User-Agent": "sand3d-index-cli"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        j = json.loads(resp.read().decode("utf-8"))
    if not j.get("rows"):
        raise RuntimeError(f"no row returned for {dataset}/{split}/{row_index}")
    return j["rows"][0]["row"]


def cmd_program(args: argparse.Namespace) -> int:
    con, _ = open_db()
    r = _get_record(con, args.id)
    if r is None:
        print(f"Not found: {args.id}", file=sys.stderr)
        return 2
    try:
        row = _fetch_row(r["dataset"], r.get("config") or "default", r["split"] or "train", int(r["row_index"]))
    except Exception as exc:  # noqa: BLE001
        print(f"program fetch failed: {exc}", file=sys.stderr)
        return 1
    if row.get("id") != r["id"]:
        print(f"row mismatch: expected {r['id']}, got {row.get('id')}", file=sys.stderr)
        return 1
    text = row.get("program") or ""
    if args.stdout:
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")
        return 0
    default_dest = os.environ.get("SAND3D_DEST") or str(pathlib.Path.cwd() / "sand3d-downloads")
    dest_dir = pathlib.Path(args.dest) if args.dest else pathlib.Path(default_dest)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dst = dest_dir / (args.name or (r["id"] + ".py"))
    if dst.exists() and not args.force:
        print(f"already exists: {dst} (use --force)", file=sys.stderr)
        return 1
    dst.write_text(text, encoding="utf-8")
    print(f"saved {dst} ({len(text)} chars)")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    con, db = open_db()
    total = con.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
    rows = con.execute(
        "SELECT dataset, COUNT(*), SUM(CASE WHEN n_joints>0 THEN 1 ELSE 0 END), COALESCE(SUM(usda_bytes),0) "
        "FROM assets GROUP BY dataset ORDER BY dataset"
    ).fetchall()
    lic = con.execute("SELECT COALESCE(source_license,'(none)'), COUNT(*) FROM assets GROUP BY 1 ORDER BY 2 DESC").fetchall()
    if args.json:
        print(json.dumps({
            "objects": total,
            "by_dataset": [{"dataset": r[0], "objects": r[1], "articulated": r[2], "usda_bytes": r[3]} for r in rows],
            "source_licenses": {r[0]: r[1] for r in lic},
            "db": str(db),
        }, ensure_ascii=False, indent=2))
        return 0
    print(f"sand3d index: {total} objects · {_size_text(con.execute('SELECT SUM(usda_bytes) FROM assets').fetchone()[0])} USD files (not bundled)")
    for r in rows:
        print(f"  {r[0]}: {r[1]} objects · {r[2]} articulated · USD {_size_text(r[3])}")
    print("source licenses: " + " · ".join(f"{r[0]} {r[1]}" for r in lic))
    print(f"db: {db}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Offline sand3d 3D model index CLI (metadata only)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="search titles/categories/prompts/attribution")
    s.add_argument("query", nargs="?", default="")
    s.add_argument("--limit", type=int, default=15, help="max results (0 = all)")
    s.add_argument("--dataset", help="e.g. objaverse, nature, simready, cad, articraft, automate")
    s.add_argument("--source", help="source label, e.g. zero-to-cad, objaverse, nvidia")
    s.add_argument("--family", help="family/domain substring")
    s.add_argument("--source-license", help="e.g. CC-BY, CC0, Apache")
    s.add_argument("--with-joints", action="store_true", help="only articulated objects (n_joints > 0)")
    s.add_argument("--min-joints", type=int)
    s.add_argument("--min-fscore", type=float)
    s.add_argument("--max-usda-mb", type=float, help="upper bound on USD file size")
    s.add_argument("--max-program-mb", type=float, help="alias of --max-usda-mb")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("show", help="full metadata for one object")
    s.add_argument("id", help="object id or asset_id")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("get", help="download one object's OpenUSD (.usda) file")
    s.add_argument("id")
    s.add_argument("--dest", help="destination directory (default: $SAND3D_DEST or ./sand3d-downloads)")
    s.add_argument("--name")
    s.add_argument("--force", action="store_true")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(func=cmd_get)

    s = sub.add_parser("program", help="fetch one object's Python source (via HF datasets-server)")
    s.add_argument("id")
    s.add_argument("--dest", help="destination directory (default: $SAND3D_DEST or ./sand3d-downloads)")
    s.add_argument("--name")
    s.add_argument("--force", action="store_true")
    s.add_argument("--stdout", action="store_true", help="print program to stdout instead of saving")
    s.set_defaults(func=cmd_program)

    s = sub.add_parser("stats", help="index overview")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_stats)
    return ap


def main() -> int:
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
