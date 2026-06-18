"""Render trend charts to docs/figures/.

Uses English category labels — robust across systems (no Thai-font dependency
in matplotlib) and readable for international recruiters. Thai labels stay in
the data and console tables.

Run:  python src/viz.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

import categories  # noqa: E402
import trends  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "gig_history.parquet"
FIG = ROOT / "docs" / "figures"

EN = {
    "ออกแบบกราฟิก": "Graphic Design",
    "เขียนและแปลภาษา": "Writing & Translation",
    "การตลาดและโฆษณา": "Marketing & Ads",
    "ภาพและเสียง": "Video & Audio",
    "ไลฟ์สไตล์": "Lifestyle",
    "เว็บและโปรแกรมมิ่ง": "Web & Programming",
    "สถาปัตย์และวิศวกรรม": "Architecture & Eng.",
    "ธุรกิจและที่ปรึกษา": "Business & Consulting",
    "เรียนพิเศษ": "Tutoring",
    "ผู้เชี่ยวชาญ AI": "AI Specialist",
    "ช่าง": "Trades",
    "เช่ารถ": "Car Rental",
    "งานพาร์ทไทม์": "Part-time",
    "อื่นๆ": "Other",
}


def _en(s: str) -> str:
    return EN.get(s, s)


def chart_share_over_time(df: pd.DataFrame, dim: str = "category", top: int = 6):
    yrs = trends.robust_years(df)
    share = trends.category_share(df, top=top, dim=dim)[yrs]
    x = [int(y) for y in yrs]
    fig, ax = plt.subplots(figsize=(9, 5))
    for name, row in share.iterrows():
        ax.plot(x, row.to_numpy(), marker="o", label=_en(name))
    ax.set_title("Thai freelance market — category share over time")
    ax.set_xlabel("Year (first Wayback capture)")
    ax.set_ylabel("Share of gigs (%)")
    ax.legend(fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    return fig


def chart_movers(df: pd.DataFrame, dim: str = "category"):
    yrs = trends.robust_years(df)
    share = trends.category_share(df, top=10_000, dim=dim)[yrs]
    delta = (share[yrs[-1]] - share[yrs[0]]).sort_values()
    fig, ax = plt.subplots(figsize=(9, 6))
    colors = ["#c0392b" if v < 0 else "#27ae60" for v in delta]
    ax.barh([_en(i) for i in delta.index], delta.to_numpy(), color=colors)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_title(f"Category share change {yrs[0]} → {yrs[-1]} (percentage points)")
    ax.set_xlabel("Δ share (pp)")
    ax.grid(axis="x", alpha=0.3)
    return fig


def chart_ai_signal(df: pd.DataFrame):
    s = trends.ai_signal(df)
    s = s[s["total_gigs"] >= 200]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot([int(y) for y in s.index], s["ai_share_%"].to_numpy(), marker="o", color="#8e44ad")
    ax.set_title("AI-related gigs as % of market (slug heuristic — undercounts)")
    ax.set_xlabel("Year")
    ax.set_ylabel("AI share (%)")
    ax.grid(alpha=0.3)
    return fig


def render_all() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    df = categories.add_category(pd.read_parquet(DATA))
    jobs = [
        (chart_share_over_time, "category_share_over_time"),
        (chart_movers, "category_movers"),
        (chart_ai_signal, "ai_signal"),
    ]
    for fn, name in jobs:
        fig = fn(df)
        out = FIG / f"{name}.png"
        fig.savefig(out, dpi=120, bbox_inches="tight")
        plt.close(fig)
        print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    render_all()
