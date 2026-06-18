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
