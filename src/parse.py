"""
Parse Wayback CDX rows into a tidy per-gig table:
  gig_id · category slug · first-capture timestamp · year · month

URL pattern:  https://fastwork.co/user/<username>/<slug>-<numeric id>
  * <slug>  = the gig's (sub)category  -> our trend dimension
  * <id>    = the gig id               -> dedup key
  * <username> is dropped on purpose (PII; we never store it — see README §Ethics)

We keep the EARLIEST capture per gig id (its first appearance in the archive).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "cdx_user.jsonl"
OUT = ROOT / "data" / "gig_history.parquet"

_URL = re.compile(r"/user/[^/]+/([a-z0-9-]+?)-(\d+)/?$", re.I)


def parse_url(url: str) -> tuple[str, str] | None:
    """Return (slug, gig_id) for a Fastwork gig URL, else None."""
    path = url.split("?")[0].rstrip("/")
    m = _URL.search(path)
    if not m:
        return None
    return m.group(1).lower(), m.group(2)


def rows_to_frame(rows) -> pd.DataFrame:
    """rows = iterable of [original, timestamp, statuscode]."""
    recs = []
    for r in rows:
        original, ts = r[0], r[1]
        parsed = parse_url(original)
        if not parsed:
            continue
        slug, gid = parsed
        recs.append(
            {"gig_id": gid, "slug": slug, "first_capture": ts, "year": ts[:4], "month": ts[:6]}
        )
    df = pd.DataFrame(recs)
    if df.empty:
        return df
    # earliest capture wins per gig
    df = df.sort_values("first_capture").drop_duplicates("gig_id", keep="first")
    return df.reset_index(drop=True)


def load_rows(path: Path = SRC):
    with path.open() as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def build(src: Path = SRC, out: Path = OUT) -> pd.DataFrame:
    df = rows_to_frame(load_rows(src))
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    return df


if __name__ == "__main__":
    if not SRC.exists():
        raise SystemExit(f"no CDX data at {SRC} — run src/collect_cdx.py first")
    df = build()
    print(f"parsed {len(df)} unique gigs -> {OUT.relative_to(ROOT)}")
    print(df["year"].value_counts().sort_index())
