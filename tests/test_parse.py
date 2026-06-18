import parse


def test_parse_url_basic():
    assert parse.parse_url("https://fastwork.co/user/john.doe/logo-design-12345") == (
        "logo-design",
        "12345",
    )


def test_parse_url_trailing_slash_and_query():
    assert parse.parse_url("https://fastwork.co/user/jane/web-development-999/?x=1") == (
        "web-development",
        "999",
    )


def test_parse_url_rejects_non_gig():
    assert parse.parse_url("https://fastwork.co/blog/how-to-freelance") is None
    assert parse.parse_url("https://fastwork.co/user/john") is None


def test_rows_to_frame_dedupes_to_earliest_capture():
    rows = [
        ["https://fastwork.co/user/a/logo-design-1", "20250101000000", "200"],
        ["https://fastwork.co/user/a/logo-design-1", "20230101000000", "200"],  # earlier
        ["https://fastwork.co/user/b/translation-2", "20240601000000", "200"],
        ["https://fastwork.co/blog/x", "20240101000000", "200"],  # ignored
    ]
    df = parse.rows_to_frame(rows)
    assert len(df) == 2  # blog row dropped, gig 1 deduped
    row1 = df[df.gig_id == "1"].iloc[0]
    assert row1["year"] == "2023"  # earliest capture kept
    assert row1["slug"] == "logo-design"


def test_rows_to_frame_empty():
    assert parse.rows_to_frame([]).empty
