# Digital Store — Full-stack starter

A Flask + SQLite MVP with a dark premium storefront, product catalog, checkout, payment proof upload, admin login, order status management, and product management.

## Run locally
1. Install Python 3.10+.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Set secure credentials before running:
   - `SECRET_KEY` = long random secret
   - `ADMIN_USER` = your admin username
   - `ADMIN_PASSWORD` = a strong unique password
5. Run: `python app.py`
6. Open `http://127.0.0.1:5000`

Admin: `http://127.0.0.1:5000/admin/login`

For a quick local demo only, the defaults are `admin` / `ChangeMe123!`. Change them before any deployment.

## Payment setup
KPay, WavePay and AYA Pay are currently **manual payment methods**. Add your own verified merchant/account details and payment instructions to `templates/checkout.html` before launch. Orders remain Pending until an admin checks the transfer and changes the status. This starter does not claim to process or verify payments automatically.

## Before going live
- Replace demo product descriptions/prices and confirm you have the right to sell each product/service.
- Use a production WSGI server (e.g. Gunicorn), HTTPS, secure environment variables, and a production database.
- Add CSRF protection, rate limiting, audit logs, backups, and stricter upload size/content validation.
- Store uploaded proof files privately rather than serving them from a public static directory.
- Add privacy/terms/refund policies and customer support contact details.
- For TikTok services/accounts, ensure the business model and account transfers comply with TikTok's current terms and applicable law. Do not sell compromised, stolen, or unauthorized accounts or use deceptive engagement.

## Structure
- `app.py`: routes, SQLite models/schema, admin authentication and order handling
- `templates/`: storefront, checkout, success and admin pages
- `static/style.css`: responsive black/purple theme


## Render deployment (persistent starter setup)
1. Push this project to a private GitHub repository.
2. In Render, choose **New → Blueprint** and connect the repository. Render reads `render.yaml`.
3. Set the `ADMIN_PASSWORD` secret when prompted. Use a strong, unique password.
4. The included persistent disk keeps the SQLite database and uploaded payment proofs across deploys. A persistent disk requires a paid Render web service; do not deploy this SQLite setup on an ephemeral free instance for real orders.
5. After deployment, open the generated `onrender.com` URL. Add a custom domain in the Render service settings when you own one.

This starter is still an MVP. Before accepting real payments, add CSRF protection, private proof-file authorization, database backups, rate limiting, and reviewed product/service policies. KPay/WavePay/AYA Pay are manual transfer methods, not automatic payment gateway integrations.
