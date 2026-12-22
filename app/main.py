import hashlib
import json
import os
import re
import secrets
import time
import urllib.parse
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent

# Configuración de seguridad para el panel de administración
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "leviathan2026")
SECRET_KEY = os.getenv("SECRET_KEY", "leviathan-change-this-secret-in-prod")

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

CATEGORY_LABELS = {
    "chombas": "Chombas y Remeras",
    "buzos": "Buzos y Camperas",
    "pantalones": "Pantalones y Joggings",
    "delantales": "Delantales y Pintores",
    "accesorios": "Medias y Accesorios",
}

AVAILABILITY_LABELS = {
    "en_stock": "En stock",
    "a_pedido": "A pedido",
    "sin_stock": "Sin stock",
}

USAGE_LABELS = {
    "diario": "Diario / Formal",
    "ed_fisica": "Ed. Física",
    "jardin": "Jardín",
}


def get_admin_token() -> str:
    return hashlib.sha256(f"{ADMIN_PASSWORD}-{SECRET_KEY}".encode()).hexdigest()


def is_admin_authenticated(request: Request) -> bool:
    token = request.cookies.get("admin_session") or ""
    return secrets.compare_digest(token, get_admin_token())


app = FastAPI(
    title="Leviathán Indumentaria - Hurlingham",
    description="Catálogo oficial de indumentaria escolar de Leviathán Indumentaria en Hurlingham",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


def get_asset_version() -> str:
    mtimes = []
    for rel in ("static/css/style.css", "static/js/app.js"):
        p = BASE_DIR / rel
        if p.exists():
            mtimes.append(int(p.stat().st_mtime))
    return str(max(mtimes)) if mtimes else "1"


templates.env.globals["asset_version"] = get_asset_version


def load_settings() -> dict:
    data_path = BASE_DIR / "data" / "settings.json"
    defaults = {
        "brand_name": "Leviathán",
        "brand_subtitle": "Indumentaria",
        "tagline": "Uniformes escolares confeccionados para durar todo el año lectivo en Hurlingham.",
        "phone_display": "011 5037-2248",
        "phone_raw": "5491150372248",
        "location": "Hurlingham, Buenos Aires",
        "address": "Consultar punto de retiro en Hurlingham",
        "hours": "Lunes a viernes 9:00 a 19:00 · Sábados 9:30 a 13:00",
        "instagram": "",
        "instagram_url": "",
        "whatsapp_greeting": "Hola Leviathán Indumentaria! Te escribo desde la web para consultar/pedir estas prendas:",
        "whatsapp_footer": "¿Me confirmás disponibilidad y cómo coordinamos el pago y retiro? ¡Gracias!",
        "payment_methods": ["Efectivo", "Transferencia bancaria", "Mercado Pago"],
        "schools": ["General / Sin escudo"],
    }
    if not data_path.exists():
        return defaults
    try:
        with open(data_path, encoding="utf-8") as f:
            data = json.load(f)
            defaults.update(data)
            return defaults
    except Exception:
        return defaults


def save_settings(settings: dict) -> None:
    data_path = BASE_DIR / "data" / "settings.json"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def load_products() -> list[dict]:
    data_path = BASE_DIR / "data" / "products.json"
    if not data_path.exists():
        return []
    with open(data_path, encoding="utf-8") as f:
        return json.load(f)


def save_products(products: list[dict]) -> None:
    data_path = BASE_DIR / "data" / "products.json"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)


def get_available_schools(products: list[dict], settings: dict) -> list[str]:
    schools: list[str] = []
    for s in settings.get("schools", []):
        clean = s.strip()
        if clean and clean not in schools:
            schools.append(clean)
    for p in products:
        clean = (p.get("school") or "").strip()
        if clean and clean not in schools:
            schools.append(clean)
    return schools


@app.api_route("/", methods=["GET", "HEAD"])
def home(request: Request):
    products = load_products()
    settings = load_settings()
    schools = get_available_schools(products, settings)
    categories = [{"id": "todos", "label": "Todo"}] + [
        {"id": key, "label": label} for key, label in CATEGORY_LABELS.items()
    ]
    usages = [{"id": "todos", "label": "Todos los usos"}] + [
        {"id": key, "label": label} for key, label in USAGE_LABELS.items()
    ]
    featured_product = next((p for p in products if p.get("is_featured")), None)
    if not featured_product and products:
        featured_product = products[0]

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "settings": settings,
            "products": products,
            "featured_product": featured_product,
            "categories": categories,
            "usages": usages,
            "schools": schools,
            "availability_labels": AVAILABILITY_LABELS,
            "usage_labels": USAGE_LABELS,
        },
    )


@app.get("/api/products")
def get_products(
    category: str | None = None,
    school: str | None = None,
    usage: str | None = None,
):
    products = load_products()
    if category and category != "todos":
        products = [p for p in products if p.get("category") == category]
    if school and school != "todos":
        products = [p for p in products if (p.get("school") or "").strip() == school.strip()]
    if usage and usage != "todos":
        products = [p for p in products if (p.get("usage") or "diario") == usage]
    return products


@app.get("/api/products/{product_id}")
def get_product(product_id: str):
    for product in load_products():
        if product.get("id") == product_id:
            return product
    raise HTTPException(status_code=404, detail="Prenda no encontrada")


class OrderItem(BaseModel):
    id: str
    name: str
    school: str | None = ""
    size: str | None = ""
    quantity: int
    price: float


class OrderRequest(BaseModel):
    items: list[OrderItem]
    customer_name: str | None = ""
    delivery_type: str | None = "Retiro en Hurlingham"
    address: str | None = ""
    notes: str | None = ""


def format_ars(amount: float) -> str:
    return f"${amount:,.0f}".replace(",", ".")


@app.post("/api/orders/whatsapp-link")
def create_whatsapp_link(order: OrderRequest):
    if not order.items:
        raise HTTPException(status_code=400, detail="El pedido debe tener al menos una prenda.")

    st = load_settings()
    lines = [
        st.get(
            "whatsapp_greeting",
            "Hola Leviathán Indumentaria! Te escribo desde la web para consultar/pedir estas prendas:",
        ),
        "",
        "*DETALLE DEL PEDIDO:*",
    ]
    total = 0.0
    for it in order.items:
        qty = max(1, it.quantity)
        subtotal = it.price * qty
        total += subtotal
        size_part = f" · Talle {it.size}" if it.size else ""
        school_part = f" ({it.school})" if it.school else ""
        lines.append(f"- {qty}x {it.name}{school_part}{size_part} — {format_ars(subtotal)}")

    lines.append("")
    lines.append(f"*Total estimado:* {format_ars(total)}")
    lines.append("")

    if order.customer_name and order.customer_name.strip():
        lines.append(f"*Nombre:* {order.customer_name.strip()}")
    if order.delivery_type and order.delivery_type.strip():
        lines.append(f"*Modalidad:* {order.delivery_type.strip()}")
    if order.address and order.address.strip():
        lines.append(f"*Zona/Dirección:* {order.address.strip()}")
    if order.notes and order.notes.strip():
        lines.append(f"*Aclaraciones:* {order.notes.strip()}")

    lines.append("")
    lines.append(
        st.get(
            "whatsapp_footer",
            "¿Me confirmás disponibilidad y cómo coordinamos el pago y retiro? ¡Gracias!",
        )
    )

    raw_text = "\n".join(lines)
    encoded_text = urllib.parse.quote(raw_text)
    phone = re.sub(r"[^0-9]+", "", st.get("phone_raw", "5491150372248")) or "5491150372248"
    wa_url = f"https://wa.me/{phone}?text={encoded_text}"

    return {
        "url": wa_url,
        "message": raw_text,
        "total": total,
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return RedirectResponse("/static/img/favicon.svg", status_code=307)


@app.get("/health")
def health_check():
    return {"status": "ok", "app": "Leviathán Indumentaria", "version": "1.0.0"}


# ==========================================
# RUTAS DE ADMINISTRACIÓN (PANEL DE CONTROL)
# ==========================================


@app.get("/admin/login")
def admin_login_page(request: Request):
    if is_admin_authenticated(request):
        return RedirectResponse("/admin", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="admin_login.html",
        context={"error": None, "settings": load_settings()},
    )


@app.post("/admin/login")
def admin_login_submit(request: Request, password: str = Form(...)):
    if secrets.compare_digest(password, ADMIN_PASSWORD):
        response = RedirectResponse("/admin", status_code=303)
        response.set_cookie(
            key="admin_session",
            value=get_admin_token(),
            httponly=True,
            max_age=60 * 60 * 24 * 30,
            samesite="lax",
        )
        return response
    return templates.TemplateResponse(
        request=request,
        name="admin_login.html",
        context={
            "error": "Contraseña incorrecta. Por favor volvé a intentar.",
            "settings": load_settings(),
        },
        status_code=401,
    )


@app.get("/admin/logout")
def admin_logout():
    response = RedirectResponse("/admin/login", status_code=303)
    response.delete_cookie("admin_session")
    return response


@app.get("/admin")
def admin_dashboard(request: Request):
    if not is_admin_authenticated(request):
        return RedirectResponse("/admin/login", status_code=303)

    products = load_products()
    settings = load_settings()

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "products": products,
            "settings": settings,
            "categories": CATEGORY_LABELS,
            "availability_labels": AVAILABILITY_LABELS,
            "usage_labels": USAGE_LABELS,
            "schools": get_available_schools(products, settings),
            "saved": request.query_params.get("saved") == "1",
            "deleted": request.query_params.get("deleted") == "1",
            "settings_saved": request.query_params.get("settings_saved") == "1",
        },
    )


@app.post("/admin/settings/save")
def admin_save_settings(
    request: Request,
    phone_display: str = Form(...),
    phone_raw: str = Form(...),
    address: str = Form(""),
    hours: str = Form(""),
    instagram: str = Form(""),
    whatsapp_greeting: str = Form(...),
    whatsapp_footer: str = Form(...),
    schools_text: str = Form(""),
):
    if not is_admin_authenticated(request):
        raise HTTPException(status_code=403, detail="No autorizado")

    st = load_settings()
    st["phone_display"] = phone_display.strip()
    st["phone_raw"] = re.sub(r"[^0-9]+", "", phone_raw.strip())
    st["address"] = address.strip()
    st["hours"] = hours.strip()
    ig_clean = instagram.strip().lstrip("@")
    st["instagram"] = ig_clean
    st["instagram_url"] = f"https://www.instagram.com/{ig_clean}/" if ig_clean else ""
    st["whatsapp_greeting"] = whatsapp_greeting.strip()
    st["whatsapp_footer"] = whatsapp_footer.strip()
    schools = [line.strip() for line in schools_text.splitlines() if line.strip()]
    if schools:
        st["schools"] = schools

    save_settings(st)
    return RedirectResponse("/admin?settings_saved=1#config-section", status_code=303)


def parse_sizes(raw: str) -> list[str]:
    items = [s.strip() for s in re.split(r"[,;/]+", raw or "") if s.strip()]
    return items or ["Único"]


def parse_size_chart(raw: str) -> dict | None:
    lines = [line.strip() for line in (raw or "").splitlines() if line.strip()]
    if len(lines) < 2:
        return None
    sep = "|" if "|" in lines[0] else (";" if ";" in lines[0] else ",")
    headers = [cell.strip() for cell in lines[0].split(sep) if cell.strip()]
    if not headers:
        return None
    rows: list[list[str]] = []
    for line in lines[1:]:
        row_sep = "|" if "|" in line else sep
        cells = [cell.strip() for cell in line.split(row_sep)]
        if not any(cells):
            continue
        padded = cells[: len(headers)] + [""] * max(0, len(headers) - len(cells))
        rows.append(padded)
    if not rows:
        return None
    return {"headers": headers, "rows": rows}


def format_size_chart(chart: dict | None) -> str:
    if not chart or not chart.get("headers") or not chart.get("rows"):
        return ""
    lines = [" | ".join(str(c) for c in chart["headers"])]
    for row in chart["rows"]:
        lines.append(" | ".join(str(c) for c in row))
    return "\n".join(lines)


templates.env.filters["format_size_chart"] = format_size_chart


@app.post("/admin/products/save")
async def admin_save_product(
    request: Request,
    id: str | None = Form(None),
    name: str = Form(...),
    school: str = Form("General / Sin escudo"),
    category: str = Form(...),
    usage: str = Form("diario"),
    price: float = Form(...),
    sizes: str = Form("6, 8, 10, 12, 14, 16"),
    size_chart_text: str = Form(""),
    availability: str = Form("en_stock"),
    badge: str = Form(""),
    fabric: str = Form(""),
    description: str = Form(...),
    image_url: str | None = Form(None),
    image_file: UploadFile | None = File(None),
    is_featured: str | None = Form(None),
):
    if not is_admin_authenticated(request):
        raise HTTPException(status_code=403, detail="No autorizado")

    products = load_products()
    existing = next((p for p in products if id and p.get("id") == id), None)

    final_image = existing.get("image", "") if existing else ""

    if image_file and image_file.filename and image_file.filename.strip():
        filename = image_file.filename.strip().lower()
        ext = Path(filename).suffix
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Formato de imagen no permitido. Usá JPG, PNG, WEBP o GIF.",
            )
        slug_base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "prenda"
        clean_name = f"{slug_base}-{int(time.time())}{ext}"
        upload_dir = BASE_DIR / "static" / "img" / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        content = await image_file.read()
        if content:
            with open(upload_dir / clean_name, "wb") as f:
                f.write(content)
            final_image = f"/static/img/uploads/{clean_name}"
    elif image_url is not None and image_url.strip():
        final_image = image_url.strip()

    category_clean = category if category in CATEGORY_LABELS else "chombas"
    category_label = CATEGORY_LABELS[category_clean]
    usage_clean = usage if usage in USAGE_LABELS else "diario"
    availability_clean = availability if availability in AVAILABILITY_LABELS else "en_stock"
    is_feat_bool = is_featured in ("true", "1", "on")

    if is_feat_bool:
        for p in products:
            p["is_featured"] = False

    payload = {
        "name": name.strip(),
        "school": school.strip() or "General / Sin escudo",
        "category": category_clean,
        "category_label": category_label,
        "usage": usage_clean,
        "price": max(0.0, float(price)),
        "sizes": parse_sizes(sizes),
        "size_chart": parse_size_chart(size_chart_text),
        "availability": availability_clean,
        "badge": badge.strip(),
        "fabric": fabric.strip(),
        "description": description.strip(),
        "image": final_image,
        "is_featured": is_feat_bool,
    }

    if existing:
        existing.update(payload)
    else:
        base_id = (
            re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or f"prenda-{int(time.time())}"
        )
        new_id = base_id
        suffix = 1
        while any(p.get("id") == new_id for p in products):
            new_id = f"{base_id}-{suffix}"
            suffix += 1
        payload["id"] = new_id
        products.append(payload)

    save_products(products)
    return RedirectResponse("/admin?saved=1", status_code=303)


@app.post("/admin/products/delete/{product_id}")
def admin_delete_product(request: Request, product_id: str):
    if not is_admin_authenticated(request):
        raise HTTPException(status_code=403, detail="No autorizado")

    products = [p for p in load_products() if p.get("id") != product_id]
    save_products(products)
    return RedirectResponse("/admin?deleted=1", status_code=303)
