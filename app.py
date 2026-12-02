
from flask import Flask, render_template, session, redirect, url_for
from functools import wraps

# Import application blueprints
from routes.auth import auth
from routes.products import products_bp
from routes.suppliers import suppliers_bp
from routes.inventory import inventory_bp
from routes.billing import billing_bp
from routes.reports import reports_bp

# Import database functions
from database import get_db_connection, create_tables


app = Flask(__name__)

# Automatically create database tables when the application starts
create_tables()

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

    # Total products
    total_products = conn.execute("""
        SELECT COUNT(*)
        FROM products
    """).fetchone()[0]

    # Today's revenue
    today_revenue = conn.execute("""
        SELECT COALESCE(SUM(final_amount), 0)
        FROM sales
        WHERE DATE(sale_date) = DATE('now', 'localtime')
    """).fetchone()[0]

    # Low stock products
    low_stock_items = conn.execute("""
        SELECT COUNT(*)
        FROM products
        WHERE quantity <= reorder_level
    """).fetchone()[0]

    # Today's total sales
    today_sales = conn.execute("""
        SELECT COUNT(*)
        FROM sales
        WHERE DATE(sale_date) = DATE('now', 'localtime')
    """).fetchone()[0]

    # Sales data for the last 7 days
    daily_sales = conn.execute("""
        SELECT
            DATE(sale_date) AS sale_day,
            SUM(final_amount) AS total
        FROM sales
        WHERE DATE(sale_date) >= DATE('now', 'localtime', '-6 days')
          AND DATE(sale_date) <= DATE('now', 'localtime')
        GROUP BY DATE(sale_date)
        ORDER BY sale_day
    """).fetchall()

    # Inventory quantity by category
    category_stock = conn.execute("""
        SELECT
            category,
            SUM(quantity) AS total_quantity
        FROM products
        GROUP BY category
        ORDER BY category
    """).fetchall()

    # Prepare sales chart data
    sales_labels = [row["sale_day"] for row in daily_sales]
    sales_values = [row["total"] for row in daily_sales]

    # Prepare inventory chart data
    category_labels = [row["category"] for row in category_stock]
    category_values = [row["total_quantity"] for row in category_stock]

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        role=session["role"],

        # Dashboard KPI values
        total_products=total_products,
        today_revenue=today_revenue,
        low_stock_items=low_stock_items,
        today_sales=today_sales,

        # Dashboard chart values
        sales_labels=sales_labels,
        sales_values=sales_values,
        category_labels=category_labels,
        category_values=category_values
    )


if __name__ == "__main__":
    app.run(debug=True)
