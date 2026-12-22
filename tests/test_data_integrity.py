import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "app" / "data"


def test_products_json_valid():
    products = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))
    assert isinstance(products, list)
    assert len(products) > 0
    seen_ids = set()
    for p in products:
        assert p["id"] not in seen_ids
        seen_ids.add(p["id"])
        assert p["name"]
        assert p["school"]
        assert p["category"]
        assert p["price"] >= 0
        assert isinstance(p["sizes"], list) and len(p["sizes"]) > 0
        if p.get("size_chart"):
            assert isinstance(p["size_chart"]["headers"], list)
            assert isinstance(p["size_chart"]["rows"], list)


def test_settings_json_valid():
    settings = json.loads((DATA_DIR / "settings.json").read_text(encoding="utf-8"))
    assert settings["brand_name"] == "Leviathán"
    assert settings["phone_raw"] == "5491150372248"
    assert settings["phone_display"] == "011 5037-2248"
