import pytest

# Skip when streamlit isn't installed (e.g. CI installs only the test deps).
pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402


def test_dashboard_renders_without_exception():
    at = AppTest.from_file("dashboard/app.py", default_timeout=60).run()
    assert not at.exception  # AppTest returns an (empty) ElementList, not None
    assert len(at.tabs) == 4
