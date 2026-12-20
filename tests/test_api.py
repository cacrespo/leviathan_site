from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_ok():
    res = client.get("/")
    assert res.status_code == 200
    assert "Leviathán" in res.text
    assert "011 5037-2248" in res.text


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
