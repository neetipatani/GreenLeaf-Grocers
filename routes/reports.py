from flask import Blueprint, render_template, session, redirect, url_for
from database import get_db_connection
from functools import wraps


reports_bp = Blueprint("reports", __name__)


# Admin access protection
def admin_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("auth.login"))

        if session.get("role") != "admin":
            return redirect(url_for("dashboard"))

        return route_function(*args, **kwargs)

    return wrapper


# Reports and Analytics Dashboard
@reports_bp.route("/reports")
@admin_required
def reports_dashboard():

    conn = get_db_connection()

    # 1. Overall Sales Summary
    summary = conn.execute("""
        SELECT
            COUNT(*) AS total_bills,
            COALESCE(SUM(final_amount), 0) AS total_revenue,
            COALESCE(AVG(final_amount), 0) AS average_bill
        FROM sales
    """).fetchone()


    # 2. Daily Sales - Last 7 Days
    daily_sales = conn.execute("""
        SELECT
            DATE(sale_date) AS sale_day,
            SUM(final_amount) AS revenue
        FROM sales
        GROUP BY DATE(sale_date)
        ORDER BY sale_day DESC
        LIMIT 7
    """).fetchall()


    # 3. Monthly Sales - Last 12 Months
    monthly_sales = conn.execute("""
        SELECT
            STRFTIME('%Y-%m', sale_date) AS sale_month,
            SUM(final_amount) AS revenue
        FROM sales
        GROUP BY STRFTIME('%Y-%m', sale_date)
        ORDER BY sale_month DESC
        LIMIT 12
    """).fetchall()


    # 4. Top 10 Best-Selling Products
    top_products = conn.execute("""
        SELECT
            products.product_name,
            SUM(sale_items.quantity) AS total_sold,
            SUM(sale_items.subtotal) AS total_sales
        FROM sale_items
        JOIN products
            ON sale_items.product_id = products.id
        GROUP BY products.id, products.product_name
        ORDER BY total_sold DESC
        LIMIT 10
    """).fetchall()


    # 5. Category-Wise Sales
    category_sales = conn.execute("""
        SELECT
            products.category,
            SUM(sale_items.subtotal) AS total_sales
        FROM sale_items
        JOIN products
            ON sale_items.product_id = products.id
        GROUP BY products.category
        ORDER BY total_sales DESC
    """).fetchall()


    # 6. Low-Stock Products
    low_stock = conn.execute("""
        SELECT
            product_name,
            quantity,
            reorder_level
        FROM products
        WHERE quantity <= reorder_level
        ORDER BY quantity ASC
    """).fetchall()


    # 7. Products Expiring Within 15 Days
    near_expiry = conn.execute("""
        SELECT
            product_name,
            quantity,
            expiry_date
        FROM products
        WHERE expiry_date IS NOT NULL
          AND expiry_date != ''
          AND DATE(expiry_date) BETWEEN DATE('now')
          AND DATE('now', '+15 days')
        ORDER BY expiry_date ASC
    """).fetchall()


    # Close database connection
    conn.close()


    # Prepare chart data and display reports
    return render_template(
        "reports/reports.html",

        # Report tables
        summary=summary,
        daily_sales=daily_sales,
        monthly_sales=monthly_sales,
        top_products=top_products,
        category_sales=category_sales,
        low_stock=low_stock,
        near_expiry=near_expiry,

        # Category Sales Chart
        category_labels=[
            row["category"] for row in category_sales
        ],
        category_values=[
            row["total_sales"] for row in category_sales
        ],

        # Top Products Chart
        top_product_labels=[
            row["product_name"] for row in top_products
        ],
        top_product_values=[
            row["total_sold"] for row in top_products
        ],

        # Daily Sales Chart
        daily_labels=[
            row["sale_day"] for row in daily_sales
        ],
        daily_values=[
            row["revenue"] for row in daily_sales
        ],

        # Monthly Sales Chart
        monthly_labels=[
            row["sale_month"] for row in monthly_sales
        ],
        monthly_values=[
            row["revenue"] for row in monthly_sales
        ]
    )
