
from flask import Blueprint, render_template, session, redirect, url_for
from database import get_db_connection
from functools import wraps
from datetime import date, timedelta

inventory_bp = Blueprint("inventory", __name__)


def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return route_function(*args, **kwargs)
    return wrapper


@inventory_bp.route("/inventory")
@login_required
def inventory_dashboard():
    conn = get_db_connection()

    products = conn.execute("""
        SELECT products.*, suppliers.supplier_name
        FROM products
        LEFT JOIN suppliers
        ON products.supplier_id = suppliers.id
        ORDER BY products.product_name
    """).fetchall()

    low_stock = conn.execute("""
        SELECT COUNT(*) FROM products
        WHERE quantity <= reorder_level
    """).fetchone()[0]

    today = date.today()
    expiry_limit = today + timedelta(days=15)

    near_expiry = conn.execute("""
        SELECT COUNT(*) FROM products
        WHERE expiry_date IS NOT NULL
        AND expiry_date != ''
        AND expiry_date BETWEEN ? AND ?
    """, (today.isoformat(), expiry_limit.isoformat())).fetchone()[0]

    conn.close()

    return render_template(
        "inventory/list.html",
        products=products,
        low_stock=low_stock,
        near_expiry=near_expiry
    )
