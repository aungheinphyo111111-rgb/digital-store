import os, sqlite3, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
DB = os.environ.get("DATABASE_PATH", "digital_store.db")
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join("static", "uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(os.path.abspath(DB)), exist_ok=True)

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT);
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
          description TEXT DEFAULT '', price INTEGER NOT NULL, stock INTEGER DEFAULT 0, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, customer_name TEXT NOT NULL, contact TEXT NOT NULL,
          product_id INTEGER NOT NULL, quantity INTEGER NOT NULL, total INTEGER NOT NULL, payment TEXT NOT NULL,
          transaction_ref TEXT DEFAULT '', proof_file TEXT DEFAULT '', status TEXT DEFAULT 'Pending',
          created_at TEXT NOT NULL, FOREIGN KEY(product_id) REFERENCES products(id));
        """)
        if not con.execute("SELECT id FROM admins LIMIT 1").fetchone():
            username = os.environ.get("ADMIN_USER", "admin")
            password = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")
            con.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)",
                        (username, generate_password_hash(password)))
        if not con.execute("SELECT id FROM products LIMIT 1").fetchone():
            con.executemany("INSERT INTO products(name,category,description,price,stock) VALUES(?,?,?,?,?)", [
                ("VPS Starter", "VPS", "Starter virtual server package. Delivery details confirmed after purchase.", 15000, 20),
                ("TikTok Boost - 1K Views", "TikTok Boost", "Promotion service. Provide your public video link at checkout.", 3000, 100),
                ("TikTok Account - Starter", "TikTok Account", "Account listing placeholder. Add verified details before publishing.", 25000, 3)
            ])

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    with db() as con:
        products = con.execute("SELECT * FROM products WHERE active=1 ORDER BY id DESC").fetchall()
    return render_template("index.html", products=products)

@app.route("/product/<int:product_id>")
def product(product_id):
    with db() as con:
        item = con.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,)).fetchone()
    if not item: abort(404)
    return render_template("product.html", product=item)

@app.route("/checkout/<int:product_id>", methods=["GET", "POST"])
def checkout(product_id):
    with db() as con:
        item = con.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,)).fetchone()
    if not item: abort(404)
    if request.method == "POST":
        name = request.form.get("customer_name", "").strip()
        contact = request.form.get("contact", "").strip()
        payment = request.form.get("payment", "")
        ref = request.form.get("transaction_ref", "").strip()
        qty = max(1, min(int(request.form.get("quantity", 1)), 20))
        if not name or not contact or payment not in ("KPay", "WavePay", "AYA Pay"):
            flash("အချက်အလက်အားလုံး မှန်ကန်စွာ ဖြည့်ပါ။", "error")
            return redirect(request.url)
        proof = request.files.get("proof")
        proof_name = ""
        if proof and proof.filename:
            ext = os.path.splitext(secure_filename(proof.filename))[1].lower()
            if ext not in (".png", ".jpg", ".jpeg", ".webp"):
                flash("ငွေလွှဲ screenshot ကို JPG, PNG သို့မဟုတ် WEBP ဖြင့် တင်ပါ။", "error")
                return redirect(request.url)
            proof_name = secrets.token_hex(12) + ext
            proof.save(os.path.join(UPLOAD_DIR, proof_name))
        with db() as con:
            con.execute("""INSERT INTO orders(customer_name,contact,product_id,quantity,total,payment,
                        transaction_ref,proof_file,created_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                        (name, contact, product_id, qty, item["price"]*qty, payment, ref, proof_name,
                         datetime.now().strftime("%Y-%m-%d %H:%M")))
            order_id = con.execute("SELECT last_insert_rowid()").fetchone()[0]
        return render_template("success.html", order_id=order_id)
    return render_template("checkout.html", product=item)

@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        with db() as con:
            admin = con.execute("SELECT * FROM admins WHERE username=?", (request.form.get("username",""),)).fetchone()
        if admin and check_password_hash(admin["password_hash"], request.form.get("password","")):
            session["admin_id"] = admin["id"]
            return redirect(url_for("dashboard"))
        flash("Username သို့မဟုတ် password မှားနေပါတယ်။", "error")
    return render_template("login.html")

@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def dashboard():
    with db() as con:
        orders = con.execute("""SELECT o.*, p.name product_name FROM orders o
          JOIN products p ON p.id=o.product_id ORDER BY o.id DESC""").fetchall()
        products = con.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
        stats = {"orders": con.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                 "pending": con.execute("SELECT COUNT(*) FROM orders WHERE status='Pending'").fetchone()[0],
                 "products": con.execute("SELECT COUNT(*) FROM products").fetchone()[0]}
    return render_template("admin.html", orders=orders, products=products, stats=stats)

@app.route("/admin/order/<int:order_id>", methods=["POST"])
@admin_required
def update_order(order_id):
    status = request.form.get("status")
    if status not in ("Pending", "Paid", "Processing", "Completed", "Rejected"):
        abort(400)
    with db() as con:
        con.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    return redirect(url_for("dashboard"))

@app.route("/admin/product", methods=["POST"])
@admin_required
def add_product():
    name = request.form.get("name","").strip()
    category = request.form.get("category","").strip()
    description = request.form.get("description","").strip()
    try: price = int(request.form.get("price", "0")); stock = int(request.form.get("stock", "0"))
    except ValueError: abort(400)
    if name and category and price >= 0 and stock >= 0:
        with db() as con:
            con.execute("INSERT INTO products(name,category,description,price,stock) VALUES(?,?,?,?,?)",
                        (name, category, description, price, stock))
    return redirect(url_for("dashboard"))

@app.route("/admin/product/<int:product_id>/toggle", methods=["POST"])
@admin_required
def toggle_product(product_id):
    with db() as con:
        con.execute("UPDATE products SET active=1-active WHERE id=?", (product_id,))
    return redirect(url_for("dashboard"))

@app.route("/admin/order/<int:order_id>/proof")
@admin_required
def proof(order_id):
    with db() as con:
        order = con.execute("SELECT proof_file FROM orders WHERE id=?", (order_id,)).fetchone()
    if not order or not order["proof_file"]: abort(404)
    return send_from_directory(UPLOAD_DIR, order["proof_file"], as_attachment=False)

@app.route("/health")
def health():
    return {"status": "ok"}

init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
