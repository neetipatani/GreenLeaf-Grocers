
from flask import Flask, render_template, session, redirect, url_for
from functools import wraps

from routes.auth import auth
from routes.products import products_bp
from routes.suppliers import suppliers_bp
from routes.inventory import inventory_bp
from routes.billing import billing_bp
from routes.reports import reports_bp
from database import get_db_connection

app = Flask(__name__)

# Secret key for managing user sessions
app.secret_key = "greenleaf_secret_key_2026"

# Register application routes
app.register_blueprint(auth)
app.register_blueprint(products_bp)
app.register_blueprint(suppliers_bp)
app.register_blueprint(inventory_bp)
app.register_blueprint(billing_bp)
app.register_blueprint(reports_bp)

# Login protection
def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return route_function(*args, **kwargs)
    return wrapper


# Home route
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("auth.login"))


# Dashboard route
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()

    total_products = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        role=session["role"],
        total_products=total_products
    )
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        username=session["username"],
        role=session["role"]
    )


if __name__ == "__main__":
    app.run(debug=True)