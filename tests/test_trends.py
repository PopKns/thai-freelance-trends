import pandas as pd

import trends


def _df():
    return pd.DataFrame(
        {
            "gig_id": list("123456"),
            "slug": [
                "logo-design",
                "logo-design",
                "translation",
                "ai-content",
                "ai-content",
                "translation",
            ],
            "year": ["2020", "2020", "2020", "2025", "2025", "2025"],
            "month": ["202001"] * 3 + ["202501"] * 3,
            "first_capture": ["20200101000000"] * 3 + ["20250101000000"] * 3,
        }
    )


def test_category_share_sums_to_100_per_year():
    share = trends.category_share(_df(), top=100)
    assert abs(share["2020"].sum() - 100) < 1e-6
    assert abs(share["2025"].sum() - 100) < 1e-6


def test_ai_signal_counts():
    out = trends.ai_signal(_df())
    assert out.loc["2025", "ai_gigs"] == 2
    assert out.loc["2020", "ai_gigs"] == 0
    assert out.loc["2025", "ai_share_%"] > 60  # 2 of 3


def test_top_movers_has_delta():
    mv = trends.top_movers(_df(), "2020", "2025", n=2)
    assert "delta_pp" in mv.columns
    # ai-content went 0% -> ~67%, should be the top gainer
    assert mv["delta_pp"].iloc[0] > 0


def _trend_df():
    # slug whose share rises 10 -> 40% steadily over 4 years (+ filler to hit min gigs)
    rows = []
    rising = {"2019": 10, "2020": 20, "2021": 30, "2022": 40}
    for yr, k in rising.items():
        rows += [{"slug": "rising", "year": yr}] * k
        rows += [{"slug": "filler", "year": yr}] * (100 - k)
    return pd.DataFrame(rows)


def test_trend_stats_detects_steady_rise():
    out = trends.trend_stats(_trend_df(), dim="slug", min_year_gigs=50)
    rising = out[out["slug"] == "rising"].iloc[0]
    assert rising["slope_pp_per_yr"] > 5      # ~+10pp/yr
    assert rising["r2"] > 0.95                # near-perfect linear fit


def test_era_share_pre_post_delta():
    df = pd.DataFrame(
        {
            "slug": ["a"] * 3 + ["b"] + ["a"] + ["b"] * 3,
            "year": ["2019", "2020", "2021", "2022"] + ["2023", "2024", "2024", "2025"],
        }
    )
    out = trends.era_share(df, split_year=2023, dim="slug")
    # 'a' dominates pre (3/4) and is minority post (1/4) -> negative delta
    assert out.loc["a", "delta_pp"] < 0
    assert out.loc["b", "delta_pp"] > 0
