# SY Wear – Flask E‑Commerce (Phase 1)

A lightweight jacket store with user auth, cart, checkout via WhatsApp, and an admin panel with CRUD.

## Features
- Client signup/login (password hashing)
- Admin role (admin/admin123) with /admin dashboard
- Product CRUD (name, price, sizes, description, image URL)
- Cart stored in session
- Checkout form -> opens WhatsApp with prefilled order message to +00923418148163
- SQLite database with sample seed data
- Bootstrap 5 responsive UI (black/red/white theme)

## Quickstart (Local)
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# First run will create database and seed sample jackets
export FLASK_APP=app.py            # Windows PowerShell: $env:FLASK_APP='app.py'
export FLASK_DEBUG=1               # optional
flask run
```

Visit: http://127.0.0.1:5000

### Admin Login
- Username: `admin`
- Password: `admin123`
- Admin panel: `/admin`

## Deployment (Render/Railway)
- Set `PYTHON_VERSION` to 3.11+ (recommended)
- Start command: `gunicorn -w 2 -b 0.0.0.0:$PORT app:app` (if using Gunicorn)
- Or `flask run --host=0.0.0.0 --port=$PORT` for a simple start
- Ensure persistent disk or use a managed DB if you need data persistence

## Notes
- This is a demo for Phase 1: payments are **WhatsApp contact only**.
- To use local images, put files in `static/img` and set jacket `image_url` to `/static/img/yourfile.jpg`.
