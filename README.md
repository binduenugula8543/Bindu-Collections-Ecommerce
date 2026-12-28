# Bindu Collections – E-commerce Platform

A full-stack e-commerce application for sarees, bangles, and jewellery, built to support online product browsing, customer accounts, shopping carts, order management, and store administration.

## Features

### Customer Features
- Browse products with category-based filtering and search.
- View individual product details, prices, availability, and stock status.
- Add products to the shopping cart and manage quantities.
- Customer registration, login, and logout.
- Manage customer profile and delivery address.
- Secure checkout for authenticated customers.
- View order history and track order status.
- Cancel eligible pending and unpaid orders.
- Download PDF order invoices.
- WhatsApp-based order communication.

### Admin Features
- Secure admin authentication.
- Add, edit, and delete products.
- Upload and manage product images.
- Manage product inventory and stock quantities.
- View and manage customer orders.
- Update order status.
- Manually verify payment status.
- Manage delivery partner information.
- Download order invoices.

### Backend and Security
- REST API built with FastAPI.
- PostgreSQL database integration.
- JWT-based authentication.
- Password hashing using Argon2.
- Role-based access control for admin and customer operations.
- Input validation and image upload validation.
- Automatic stock validation and deduction during order creation.
- Database and product-image backup utilities.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Authentication | JWT, Argon2 |
| API Communication | Axios |
| Invoice Generation | ReportLab |
| Testing | Pytest |
| Version Control | Git, GitHub |

## Project Structure

```text
Bindu-Collections-Ecommerce/
│
├── backend/
│   ├── app/
│   ├── scripts/
│   ├── tests/
│   ├── storage/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── add_payment_delivery_fields.sql
├── README.md
└── .gitignore
```

## Requirements

- Python 3.12+
- Node.js 22+
- npm
- PostgreSQL
- Git

PostgreSQL command-line utilities are also required for database backup operations.

## Installation and Setup

The following instructions use Windows PowerShell.

### 1. Clone the Repository

```powershell
git clone https://github.com/binduenugula8543/Bindu-Collections-Ecommerce.git

cd Bindu-Collections-Ecommerce
```

### 2. Backend Setup

Create and activate a Python virtual environment:

```powershell
py -3.12 -m venv backend\venv

.\backend\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip

pip install -r .\backend\requirements.txt

pip install -r .\backend\requirements-dev.txt
```

Configure environment variables:

```powershell
Copy-Item .\backend\.env.example .\backend\.env
```

Edit `backend\.env` locally and configure:

- PostgreSQL host, port, database name, username, and password.
- Admin username and Argon2 password hash.
- A strong, randomly generated JWT secret.
- JWT algorithm and token expiry.
- Allowed frontend origins.

Never commit or share `.env` files or authentication secrets.

Start the backend from the repository root:

```powershell
$env:PYTHONPATH = ".\backend"

.\backend\venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir backend
```

Backend API:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open a second PowerShell terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend:

`http://localhost:5173`

Configure `VITE_API_BASE_URL` if the frontend API URL needs to be changed. The backend's `FRONTEND_ORIGINS` must contain the exact frontend origin.

## Running Tests

Run backend tests from the repository root:

```powershell
$env:PYTHONPATH = ".\backend"

.\backend\venv\Scripts\python.exe -m pytest -q .\backend\tests
```

Build the frontend:

```powershell
cd frontend

npm run build
```

## Database and Image Backups

The project includes utilities for backing up the PostgreSQL database and uploaded product images.

Run the full backup from the repository root:

```powershell
.\backend\venv\Scripts\python.exe .\backend\scripts\run_full_backup.py
```

Verify a product-image backup archive:

```powershell
python .\backend\scripts\product_images_backup.py verify --file .\backups\product_images_YYYYMMDD_HHMMSS.zip
```

Database dumps and product-image archives are separate backup artifacts.

**Backup recommendations:**
- Keep backups in a secure, encrypted, off-site location.
- Do not rely exclusively on backups stored on the same computer.
- Test restoration using a separate, empty database.
- Never restore over the live store database without a verified backup and a reviewed recovery plan.

## Important Project Notes

- Payment verification is manual; no payment gateway integration is currently included.
- Delivery partner details are managed manually; automatic Rapido integration is not included.
- WhatsApp checkout prepares order communication; it does not automatically complete a payment.
- Generated PDF invoices are order invoices, not GST tax invoices.
- The included `add_payment_delivery_fields.sql` is an incremental migration, not a complete initial database schema.

## Production Deployment Checklist

This repository is not yet deployed to production.

Before launching the application:

1. Review and rotate credentials that may have been exposed in earlier shared archives.
2. Provision a dedicated production PostgreSQL database.
3. Review the complete database schema and migration process.
4. Configure persistent image storage or object storage.
5. Configure production environment variables and secure secrets.
6. Restrict CORS to the actual production frontend domain.
7. Deploy the frontend and backend behind HTTPS.
8. Replace the in-memory login rate limiter with a shared limiter when using multiple workers or instances.
9. Configure automated off-site backups and test database restoration.
10. Run backend tests, frontend builds, and end-to-end customer and admin tests in the deployment environment.

## Author

**Bindu Enugula**

GitHub: [binduenugula8543](https://github.com/binduenugula8543)

Repository: [Bindu Collections – E-commerce Platform](https://github.com/binduenugula8543/Bindu-Collections-Ecommerce)
