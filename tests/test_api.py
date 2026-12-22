from fastapi.testclient import TestClient

from app.main import app, parse_size_chart

client = TestClient(app)


def test_home_ok():
    res = client.get("/")
    assert res.status_code == 200
    assert "Leviathán" in res.text
    assert "Uniformes hechos para durar todo el año." in res.text
    assert (
        "Elegí el colegio, seleccioná la prenda, el talle y enviá tu pedido directo por WhatsApp."
        in res.text
    )
    assert "Tabla de talles" in res.text
    assert "011 5037-2248" in res.text
    assert "WhatsApp 011 5037-2248" not in res.text
    assert "header-nav" not in res.text
    assert "search-filter" not in res.text
    assert "/static/js/app.js?v=" in res.text


def test_parse_size_chart():
    chart = parse_size_chart("Talle | Pecho (cm) | Largo (cm)\n6 | 36 | 47\n8 | 39 | 51")
    assert chart == {
        "headers": ["Talle", "Pecho (cm)", "Largo (cm)"],
        "rows": [["6", "36", "47"], ["8", "39", "51"]],
    }
    assert parse_size_chart("") is None
    assert parse_size_chart("Solo encabezado") is None


def test_health_ok():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_products_endpoint_and_filters():
    res = client.get("/api/products")
    assert res.status_code == 200
    products = res.json()
    assert len(products) >= 1

    res_cat = client.get("/api/products?category=chombas")
    assert res_cat.status_code == 200
    assert all(p["category"] == "chombas" for p in res_cat.json())

    res_usage = client.get("/api/products?usage=ed_fisica")
    assert res_usage.status_code == 200
    assert len(res_usage.json()) >= 1
    assert all(p["usage"] == "ed_fisica" for p in res_usage.json())

    res_school = client.get("/api/products?school=Lincoln")
    assert res_school.status_code == 200
    assert len(res_school.json()) >= 1
    assert all(p["school"] == "Lincoln" for p in res_school.json())


def test_product_not_found():
    res = client.get("/api/products/no-existe-esta-prenda")
    assert res.status_code == 404


def test_whatsapp_link_includes_school_and_size():
    payload = {
        "items": [
            {
                "id": "chomba-pique-blanca",
                "name": "Chomba Piqué Blanca Manga Corta",
                "school": "General / Sin escudo",
                "size": "12",
                "quantity": 2,
                "price": 18500,
            }
        ],
        "customer_name": "Lucía",
        "delivery_type": "Retiro en Hurlingham",
    }
    res = client.post("/api/orders/whatsapp-link", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 37000
    assert data["url"].startswith("https://wa.me/5491150372248?text=")
    assert "Talle 12" in data["message"]
    assert "General / Sin escudo" in data["message"]


def test_whatsapp_link_empty_cart():
    res = client.post("/api/orders/whatsapp-link", json={"items": []})
    assert res.status_code == 400


def test_admin_requires_auth():
    res = client.get("/admin", follow_redirects=False)
    assert res.status_code == 303
    assert res.headers["location"] == "/admin/login"
