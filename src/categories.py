"""Roll subcategory slugs up to Fastwork's ~13 top categories.

`category_map.json` (committed) maps each subcategory slug -> a canonical
category name. Fastwork renamed its taxonomy over the years (e.g. an old
"Graphic & Design" and a newer "ออกแบบกราฟิก" are the same thing), so the map
also *canonicalizes* those drifting labels to a single name. See
build_category_map.py for how it was generated (covers ~98% of gigs).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "category_map.json"


def load_map(path: Path = MAP) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def add_category(df: pd.DataFrame, mapping: dict | None = None, default: str = "อื่นๆ") -> pd.DataFrame:
    """Add a `category` column by mapping `slug`; unmapped slugs -> default."""
    mapping = mapping if mapping is not None else load_map()
    out = df.copy()
    out["category"] = out["slug"].map(mapping).fillna(default)
    return out
