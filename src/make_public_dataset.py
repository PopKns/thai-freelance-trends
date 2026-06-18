"""
Build the publishable dataset shipped with the deployed dashboard.

The full data/gig_history.parquet stays gitignored. For the deploy we ship a
minimal, fully-anonymized slice: just slug + year + month — no gig_id, no
capture URL. That's all the dashboard needs (it derives category from slug),
and it carries nothing that could identify a gig or seller.

Run:  python src/make_public_dataset.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "gig_history.parquet"
OUT = ROOT / "data_public" / "gig_history.parquet"

KEEP = ["slug", "year", "month"]


def build(src: Path = SRC, out: Path = OUT) -> pd.DataFrame:
    df = pd.read_parquet(src)[KEEP]
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    return df


if __name__ == "__main__":
    if not SRC.exists():
        raise SystemExit(f"no dataset at {SRC} — run collect_cdx.py + parse.py first")
    df = build()
    print(f"wrote {OUT.relative_to(ROOT)} ({len(df)} rows, cols={list(df.columns)})")
