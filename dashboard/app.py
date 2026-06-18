"""
Streamlit dashboard — Thai freelance market trends over time.

Run:  streamlit run dashboard/app.py

Uses the full local dataset in dev, falls back to the committed sanitized
public dataset on deploy (Streamlit Community Cloud). Charts are Streamlit-native
(no matplotlib), so Thai category labels render fine.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = str(ROOT / "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import categories  # noqa: E402
import trends  # noqa: E402

_FULL = ROOT / "data" / "gig_history.parquet"
_PUBLIC = ROOT / "data_public" / "gig_history.parquet"
DATA = _FULL if _FULL.exists() else _PUBLIC


def load() -> pd.DataFrame:
    return categories.add_category(pd.read_parquet(DATA))


def main() -> None:  # pragma: no cover - UI glue
    import streamlit as st

    st.set_page_config(page_title="เทรนด์ตลาดฟรีแลนซ์ไทย", layout="wide")

    if not DATA.exists():
        st.error("ยังไม่มีชุดข้อมูล — รัน `python src/collect_cdx.py` แล้ว `python src/parse.py`")
        st.stop()

    df = load()
    st.title("📈 เทรนด์ตลาดฟรีแลนซ์ไทย (Fastwork, 2019–2026)")
    st.caption(
        "สร้างจากประวัติ Wayback Machine — แสดง *สัดส่วน %* ต่อปี (ไม่ใช่จำนวนดิบ). "
        "ปีที่ archive เป็น proxy ของวันที่เห็น gig ไม่ใช่วันสร้าง · correlation ไม่ใช่ causation"
    )

    with st.sidebar:
        st.header("🔎 ตัวเลือก")
        dim_label = st.radio("ระดับ", ["หมวดใหญ่ (13)", "หมวดย่อย (slug)"])
        dim = "category" if dim_label.startswith("หมวดใหญ่") else "slug"
        top = st.slider("จำนวนหมวดที่แสดง", 4, 15, 8)

    yrs = trends.robust_years(df)
    tab1, tab2, tab3, tab4 = st.tabs(
        ["ส่วนแบ่งตามเวลา", "โต/หด", "เทรนด์จริงหรือ noise", "ผลกระทบ AI"]
    )

    with tab1:
        st.subheader("ส่วนแบ่งของแต่ละหมวดในแต่ละปี (%)")
        share = trends.category_share(df, top=top, dim=dim)
        st.line_chart(share.T)
        st.dataframe(share, width="stretch")

    with tab2:
        st.subheader(f"เปลี่ยนแปลงส่วนแบ่ง {yrs[0]} → {yrs[-1]} (percentage points)")
        full = trends.category_share(df, top=10_000, dim=dim)[yrs]
        delta = (full[yrs[-1]] - full[yrs[0]]).sort_values()
        st.bar_chart(delta)

    with tab3:
        st.subheader(f"slope (pp/ปี) + R² · {yrs[0]}–{yrs[-1]}")
        st.caption("R² สูง = เทรนด์นิ่ง/จริง · R² ต่ำ = ผันผวน อย่าด่วนสรุป")
        st.dataframe(trends.trend_stats(df, dim=dim), width="stretch")

    with tab4:
        st.subheader("ก่อน vs หลัง generative AI (แบ่งปี 2023)")
        st.dataframe(trends.era_share(df, dim=dim), width="stretch")
        st.subheader("สัดส่วน gig ที่ระบุ AI ตรงๆ (heuristic — นับเฉพาะที่โฆษณาว่าใช้ AI)")
        ai = trends.ai_signal(df)
        st.line_chart(ai[ai["total_gigs"] >= 200]["ai_share_%"])


if __name__ == "__main__":
    main()
