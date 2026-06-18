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

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "gig_history.parquet"

# slug-text heuristic only (CDX gives URLs, not titles) — undercounts AI gigs
# filed under generic slugs; cross-check with a live snapshot. See README.
AI_KW = re.compile(
    r"(?:^|-)ai(?:-|$)|chatbot|chatgpt|gpt|prompt|automation|midjourney|generative", re.I
)


def category_share(df: pd.DataFrame, top: int = 12, dim: str = "slug") -> pd.DataFrame:
    """% share of each `dim` value within each year (index=dim, columns=years)."""
    counts = df.groupby(["year", dim]).size().rename("n").reset_index()
    counts["share"] = counts["n"] / counts.groupby("year")["n"].transform("sum") * 100
    pivot = counts.pivot(index=dim, columns="year", values="share").fillna(0.0)
    order = df[dim].value_counts().head(top).index
    return pivot.loc[[s for s in order if s in pivot.index]].round(2)


def top_movers(df: pd.DataFrame, start: str, end: str, n: int = 10, dim: str = "slug") -> pd.DataFrame:
    """Biggest share gains/losses (percentage points) between two years."""
    share = category_share(df, top=10_000, dim=dim)
    missing = [y for y in (start, end) if y not in share.columns]
    if missing:
        raise ValueError(f"year(s) {missing} not present; have {list(share.columns)}")
    delta = (share[end] - share[start]).rename("delta_pp")
    out = pd.concat(
        [share[start].rename("start_%"), share[end].rename("end_%"), delta], axis=1
    ).sort_values("delta_pp", ascending=False)
    return pd.concat([out.head(n), out.tail(n)]).round(2)


def trend_stats(df: pd.DataFrame, dim: str = "category", min_year_gigs: int = 200) -> pd.DataFrame:
    """Per-category linear trend of yearly share: slope (pp/year) + R².

    A light, honest model — quantifies "is this rise/fall a real trend or noise?"
    over the well-sampled years. High |slope| with high R² = a steady trend;
    low R² = noisy/flat. NOT a forecast and not a heavy ML model.
    """
    yrs = robust_years(df, min_year_gigs)
    share = category_share(df, top=10_000, dim=dim)[yrs]
    x = np.array([int(y) for y in yrs], dtype=float)
    rows = []
    for name, row in share.iterrows():
        y = row.to_numpy(dtype=float)
        slope, intercept = np.polyfit(x, y, 1)
        yhat = slope * x + intercept
        ss_res = float(((y - yhat) ** 2).sum())
        ss_tot = float(((y - y.mean()) ** 2).sum())
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
        rows.append(
            {dim: name, "slope_pp_per_yr": round(slope, 3), "r2": round(r2, 2),
             "start_%": round(float(y[0]), 2), "end_%": round(float(y[-1]), 2)}
        )
    return pd.DataFrame(rows).sort_values("slope_pp_per_yr", ascending=False).reset_index(drop=True)


def era_share(df: pd.DataFrame, split_year: int = 2023, dim: str = "category") -> pd.DataFrame:
    """Share (%) of each category before vs after `split_year`, and the delta.

    Default split = 2023, when generative AI (ChatGPT/Midjourney) went mainstream.
    Caveat: share is relative (a category can fall just because another rose) and
    this is correlation, not proof of causation — see README.
    """
    d = df[df["year"].astype(int).between(2019, 2025)].copy()
    d["era"] = np.where(d["year"].astype(int) < split_year, "pre", "post")
    counts = d.groupby(["era", dim]).size().rename("n").reset_index()
    counts["share"] = counts["n"] / counts.groupby("era")["n"].transform("sum") * 100
    pivot = counts.pivot(index=dim, columns="era", values="share").fillna(0.0)
    pivot["delta_pp"] = pivot.get("post", 0.0) - pivot.get("pre", 0.0)
    return pivot[["pre", "post", "delta_pp"]].sort_values("delta_pp").round(2)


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
    import categories

    df = categories.add_category(pd.read_parquet(DATA))
    yrs = robust_years(df)
    print("=== gigs per year (capture volume — NOT comparable across years) ===")
    print(df["year"].value_counts().sort_index().to_string())

    print("\n=== TOP-CATEGORY share (%) by year ===")
    print(category_share(df, dim="category").to_string())
    if len(yrs) >= 2:
        print(f"\n=== category movers {yrs[0]} -> {yrs[-1]} (pp; years with >=200 gigs) ===")
        print(top_movers(df, yrs[0], yrs[-1], dim="category").to_string())

    print("\n=== subcategory movers (more granular) ===")
    if len(yrs) >= 2:
        print(top_movers(df, yrs[0], yrs[-1], dim="slug").to_string())

    print(f"\n=== category trend slope (pp/year) + R^2 over {yrs[0]}-{yrs[-1]} ===")
    print(trend_stats(df, dim="category").to_string(index=False))

    print("\n=== AI-slug signal by year ===")
    print(ai_signal(df).to_string())


if __name__ == "__main__":
    _main()
