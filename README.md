# Leviathán Indumentaria — Catálogo Escolar (Hurlingham)

Sitio web mobile-first y catálogo interactivo de indumentaria escolar con pasarela de pedidos por WhatsApp para **Leviathán Indumentaria** (Hurlingham, Buenos Aires).

## Stack

- **Backend:** FastAPI + Jinja2
- **Gestión de dependencias:** `uv`
- **Datos:** JSON persistido en volumen (`app/data/products.json` y `app/data/settings.json`)
- **Despliegue:** Docker / Docker Compose + GitHub Actions → GHCR (`ghcr.io/cacrespo/leviathan_site:latest`)

## Desarrollo local

```bash
uv sync
uv run python run.py
```

Abrí `http://localhost:8000` (catálogo) o `http://localhost:8000/admin` (administración).

## Tests y lint

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```

## Variables de entorno en producción

Copiar `.env.sample` a `.env` y configurar:

- `ADMIN_PASSWORD`: clave de acceso a `/admin`
- `SECRET_KEY`: clave secreta para firmar la cookie de sesión
- `PORT`: puerto expuesto por Docker Compose (default `8084`)
