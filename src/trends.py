"""
Turn the per-gig capture history into market trends over time.

KEY METHODOLOGY (read this before trusting any number — see README too):
  * "year" = the year Wayback FIRST captured a gig — a proxy for when it
    appeared, NOT its true creation date.
  * Wayback's crawl volume differs wildly per year (some years ~10k captures,
    others ~46k), so ABSOLUTE counts per year are NOT comparable across years.
    We therefore report each category's SHARE (%) within a year, which
    normalizes that crawl-volume bias. Trust the mix, not the magnitude.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "gig_history.parquet"

# slug-text heuristic only (CDX gives URLs, not titles) — undercounts AI gigs
# filed under generic slugs; cross-check with a live snapshot. See README.
AI_KW = re.compile(
    r"(?:^|-)ai(?:-|$)|chatbot|chatgpt|gpt|prompt|automation|midjourney|generative", re.I
)


def category_share(df: pd.DataFrame, top: int = 12) -> pd.DataFrame:
    """% share of each slug within each year (index=slug, columns=years)."""
    counts = df.groupby(["year", "slug"]).size().rename("n").reset_index()
    counts["share"] = counts["n"] / counts.groupby("year")["n"].transform("sum") * 100
    pivot = counts.pivot(index="slug", columns="year", values="share").fillna(0.0)
    order = df["slug"].value_counts().head(top).index
    return pivot.loc[[s for s in order if s in pivot.index]].round(2)


def top_movers(df: pd.DataFrame, start: str, end: str, n: int = 10) -> pd.DataFrame:
    """Biggest share gains/losses (percentage points) between two years."""
    share = category_share(df, top=10_000)
    missing = [y for y in (start, end) if y not in share.columns]
    if missing:
        raise ValueError(f"year(s) {missing} not present; have {list(share.columns)}")
    delta = (share[end] - share[start]).rename("delta_pp")
    out = pd.concat(
        [share[start].rename("start_%"), share[end].rename("end_%"), delta], axis=1
    ).sort_values("delta_pp", ascending=False)
    return pd.concat([out.head(n), out.tail(n)]).round(2)


def ai_signal(df: pd.DataFrame) -> pd.DataFrame:
    """Share of AI-related slugs per year (heuristic — undercounts; see caveats)."""
    d = df.copy()
    d["is_ai"] = d["slug"].str.contains(AI_KW)
    out = d.groupby("year")["is_ai"].agg(ai_gigs="sum", total_gigs="count")
    out["ai_share_%"] = (out["ai_gigs"] / out["total_gigs"] * 100).round(2)
    return out


def robust_years(df: pd.DataFrame, min_gigs: int = 200) -> list[str]:
    """Years with a big enough sample to compare share reliably (avoids noisy tails)."""
    counts = df["year"].value_counts()
    return sorted(y for y, n in counts.items() if n >= min_gigs)


def _main() -> None:
    df = pd.read_parquet(DATA)
    print("=== gigs per year (capture volume — NOT comparable across years) ===")
    print(df["year"].value_counts().sort_index().to_string())
    print("\n=== category share (%) by year ===")
    print(category_share(df).to_string())
    yrs = robust_years(df)
    if len(yrs) >= 2:
        print(f"\n=== top movers {yrs[0]} -> {yrs[-1]} (percentage points; years with >=200 gigs) ===")
        print(top_movers(df, yrs[0], yrs[-1]).to_string())
    print("\n=== AI-slug signal by year ===")
    print(ai_signal(df).to_string())


if __name__ == "__main__":
    _main()
