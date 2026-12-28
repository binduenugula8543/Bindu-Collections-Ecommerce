# Bindu Collections

Full-stack store application for product catalogue, customer accounts, cart/checkout,
orders, admin operations, payment verification, delivery updates, and PDF order invoices.

## Project layout

- `backend/` — FastAPI API, PostgreSQL access, authentication, image uploads, invoices, and backup scripts.
- `frontend/` — React + Vite customer/admin application.
- `backend/storage/product_images/` — local uploaded product images (included in this source package).
- `add_payment_delivery_fields.sql` — incremental SQL migration for payment and delivery fields.

## Requirements

- Python 3.12+ (use the project's tested Windows Python environment if available).
- Node.js 22+ and npm.
- PostgreSQL 18 (the existing database must be preserved).
- PostgreSQL command-line utilities (`pg_dump.exe`, `pg_restore.exe`) for database backup.

## Local setup (Windows PowerShell)

### 1. Backend

```powershell
cd C:\Bindu-Collections\backend
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend\.env` locally with your own database and authentication settings.
Never commit or share `.env`. Generate a new strong JWT secret and configure an Argon2
admin password hash. Do not paste secrets into chat.

Start the API from the repository root:

```powershell
cd C:\Bindu-Collections
.\backend\venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir backend
```

API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend

Open a second PowerShell window:

```powershell
cd C:\Bindu-Collections\frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Frontend: `http://localhost:5173`

`VITE_API_BASE_URL` controls the API base URL. `FRONTEND_ORIGINS` in the backend `.env`
must contain the exact frontend origin(s), comma-separated.

## Backups

From the repository root, with the backend environment configured:

```powershell
.\backend\venv\Scripts\python.exe .\backend\scripts\run_full_backup.py
```

This runs the PostgreSQL backup utility and then creates a timestamped ZIP of uploaded
product images. Each step verifies its output. Backup files are written to `backups/`.
The backup process does not restore, delete, or modify application records.

Verify an existing product-image archive:

```powershell
python .\backend\scripts\product_images_backup.py verify --file .\backups\product_images_YYYYMMDD_HHMMSS.zip
```

The database dump and product-image ZIP are separate. Copy backups to an encrypted,
off-site location; a backup stored only on the same laptop is not disaster recovery.
Test restores only into a separately created, empty database. Never restore over the
live store database.

## Important deployment notes

This repository is not yet a production deployment. Before going live:

1. Rotate any credentials that may have been included in an earlier shared archive.
2. Provision a production PostgreSQL database and document/review the complete schema
   migration path. The included SQL file is incremental, not a complete initial schema.
3. Configure persistent image storage or object storage; local container filesystems may
   be ephemeral.
4. Set production-only environment variables and exact frontend CORS origins.
5. Deploy the API and frontend behind HTTPS with a custom domain.
6. Replace the in-memory login rate limiter with a shared/distributed limiter if running
   multiple API workers/instances.
7. Configure off-site database and image backups and perform a separate restore drill.
8. Run backend tests, frontend lint/build, and end-to-end customer/admin workflows on
   the deployed environment before launch.

## Safety

- Do not share `.env`, `.env.backup`, database dumps, customer exports, or production secrets.
- Do not run database restore or migration commands against the live database without a
  fresh verified backup and an explicitly reviewed change plan.
- The PDF invoice is an order invoice, not a GST tax invoice.
