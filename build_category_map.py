"""
(Re)build category_map.json — subcategory slug -> canonical top category.

One-off / occasional dev tool. Learns most pairs from the sister project's
dataset (which carries both subcategory slug and top category), canonicalizes
Fastwork's drifting category labels to ~13 clean names, then adds a manual
supplement for high-volume legacy slugs the sister sample didn't cover.

Requires the sister repo checked out alongside this one:
  ../fastwork-market-intel/data/listings.parquet

Run:  python build_category_map.py
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
SISTER = ROOT.parent / "fastwork-market-intel" / "data" / "listings.parquet"
OUT = ROOT / "category_map.json"

# collapse Fastwork's renamed/duplicated labels into one canonical name each
CANON = {
    "Graphic & Design": "ออกแบบกราฟิก",
    "ออกแบบกราฟิก": "ออกแบบกราฟิก",
    "ออกแบบและ กราฟฟิค": "ออกแบบกราฟิก",
    "Web & Programming": "เว็บและโปรแกรมมิ่ง",
    "เว็บไซต์และเทคโนโลยี": "เว็บและโปรแกรมมิ่ง",
    "การตลาดและโฆษณา": "การตลาดและโฆษณา",
    "โฆษณาการตลาด": "การตลาดและโฆษณา",
    "ภาพ เสียงและโปรดักชัน": "ภาพและเสียง",
    "ภาพและเสียง": "ภาพและเสียง",
    "ทนาย บัญชีและที่ปรึกษา": "ธุรกิจและที่ปรึกษา",
    "ธุรกิจและที่ปรึกษา": "ธุรกิจและที่ปรึกษา",
}

# high-volume legacy slugs missing from the sister sample (assigned by inspection)
MANUAL = {
    "3d-2d-model": "ออกแบบกราฟิก",
    "draw-draft": "สถาปัตย์และวิศวกรรม",
    "interior-design": "สถาปัตย์และวิศวกรรม",
    "sound-engineering": "ภาพและเสียง",
    "page-admin": "การตลาดและโฆษณา",
    "fanpage": "การตลาดและโฆษณา",
    "blogger-review": "การตลาดและโฆษณา",
    "pretty-reviews": "การตลาดและโฆษณา",
    "commercial-registration": "ธุรกิจและที่ปรึกษา",
    "typing": "งานพาร์ทไทม์",
    "web-design": "เว็บและโปรแกรมมิ่ง",
}


def build() -> dict:
    sis = pd.read_parquet(SISTER)
    learned: dict[str, str] = {}
    for _, r in sis.iterrows():
        sc = r.get("subcategory")
        try:
            sc = ast.literal_eval(sc) if isinstance(sc, str) else sc
        except (ValueError, SyntaxError):
            continue
        if isinstance(sc, dict) and sc.get("slug"):
            learned[sc["slug"]] = r.get("category_title")
    mapping = {slug: CANON.get(cat, cat) for slug, cat in learned.items()}
    mapping.update(MANUAL)
    return mapping


if __name__ == "__main__":
    if not SISTER.exists():
        raise SystemExit(f"sister dataset not found at {SISTER}")
    mapping = build()
    OUT.write_text(json.dumps(mapping, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}: {len(mapping)} entries, {len(set(mapping.values()))} canonical categories")
