import pandas as pd

import categories


def test_add_category_maps_known_and_defaults_unknown():
    df = pd.DataFrame({"slug": ["logo-design", "totally-unknown-slug"]})
    out = categories.add_category(
        df, mapping={"logo-design": "ออกแบบกราฟิก"}, default="อื่นๆ"
    )
    assert out["category"].tolist() == ["ออกแบบกราฟิก", "อื่นๆ"]


def test_committed_map_loads_and_is_sane():
    m = categories.load_map()
    assert len(m) > 100
    assert m.get("logo-design")  # a staple slug is mapped
    # canonical set is a small, clean taxonomy (not the drifting raw labels)
    assert len(set(m.values())) <= 16
