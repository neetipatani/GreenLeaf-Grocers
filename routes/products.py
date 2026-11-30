
import csv
import io
import math

from datetime import datetime
from functools import wraps
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, send_file
)

from database import get_db_connection


products_bp = Blueprint("products", __name__)


# Only logged-in admins can manage products
def admin_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("auth.login"))

        if session.get("role") != "admin":
            flash("You are not authorized to access this page.")
            return redirect(url_for("dashboard"))

        return route_function(*args, **kwargs)

    return wrapper


# View all products
@products_bp.route("/products")
@admin_required
def list_products():

    conn = get_db_connection()

    products = conn.execute("""
        SELECT products.*, suppliers.supplier_name
        FROM products
        LEFT JOIN suppliers
        ON products.supplier_id = suppliers.id
        ORDER BY products.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "products/list.html",
        products=products
    )


# Export products to CSV
@products_bp.route("/products/export")
@admin_required
def export_products():

    conn = get_db_connection()

    products = conn.execute("""
        SELECT
            products.product_name,
            products.category,
            products.price,
            products.quantity,
            suppliers.supplier_name,
            products.expiry_date,
            products.reorder_level
        FROM products
        LEFT JOIN suppliers
        ON products.supplier_id = suppliers.id
        ORDER BY products.product_name
    """).fetchall()

    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    # CSV column headings
    writer.writerow([
        "product_name",
        "category",
        "price",
        "quantity",
        "supplier_name",
        "expiry_date",
        "reorder_level"
    ])

    # Product records
    for product in products:
        writer.writerow([
            product["product_name"],
            product["category"],
            product["price"],
            product["quantity"],
            product["supplier_name"] or "",
            product["expiry_date"] or "",
            product["reorder_level"]
        ])

    csv_data = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    output.close()

    return send_file(
        csv_data,
        mimetype="text/csv",
        as_attachment=True,
        download_name="greenleaf_products.csv"
    )


# Import products from CSV
@products_bp.route("/products/import", methods=["GET", "POST"])
@admin_required
def import_products():

    if request.method == "POST":

        uploaded_file = request.files.get("file")

        if not uploaded_file or uploaded_file.filename == "":
            flash("Please select a CSV file.")
            return redirect(url_for("products.list_products"))

        if not uploaded_file.filename.lower().endswith(".csv"):
            flash("Only CSV files are allowed.")
            return redirect(url_for("products.list_products"))

        conn = get_db_connection()

        try:
            # Read CSV file
            file_content = uploaded_file.stream.read().decode("utf-8-sig")
            csv_file = io.StringIO(file_content)

            reader = csv.DictReader(csv_file)

            required_columns = {
                "product_name",
                "category",
                "price",
                "quantity",
                "supplier_name",
                "expiry_date",
                "reorder_level"
            }

            if not reader.fieldnames:
                flash("The CSV file is empty.")
                return redirect(url_for("products.list_products"))

            # Normalize column headings
            reader.fieldnames = [
                heading.strip().lower()
                for heading in reader.fieldnames
            ]

            if not required_columns.issubset(set(reader.fieldnames)):
                flash(
                    "Invalid CSV format. Please use the GreenLeaf "
                    "product CSV template."
                )
                return redirect(url_for("products.list_products"))

            imported_count = 0
            skipped_count = 0

            # Read each product row
            for row in reader:

                try:
                    product_name = (row.get("product_name") or "").strip()
                    category = (row.get("category") or "").strip()

                    if not product_name or not category:
                        raise ValueError("Missing product name or category.")

                    price = float(row["price"])
                    quantity = int(row["quantity"])
                    reorder_level = int(row["reorder_level"])

                    if not math.isfinite(price):
                        raise ValueError("Invalid price.")

                    if price < 0 or quantity < 0 or reorder_level < 0:
                        raise ValueError("Negative values are not allowed.")

                    # Match supplier name with existing supplier
                    supplier_name = (row.get("supplier_name") or "").strip()

                    supplier_id = None

                    if supplier_name:
                        supplier = conn.execute("""
                            SELECT id
                            FROM suppliers
                            WHERE LOWER(supplier_name) = LOWER(?)
                        """, (supplier_name,)).fetchone()

                        if supplier is None:
                            raise ValueError("Supplier not found.")

                        supplier_id = supplier["id"]

                    # Validate expiry date
                    expiry_date = (row.get("expiry_date") or "").strip() or None

                    if expiry_date:
                        datetime.strptime(expiry_date, "%Y-%m-%d")

                    # Insert product
                    conn.execute("""
                        INSERT INTO products
                        (
                            product_name,
                            category,
                            price,
                            quantity,
                            supplier_id,
                            expiry_date,
                            reorder_level
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        product_name,
                        category,
                        price,
                        quantity,
                        supplier_id,
                        expiry_date,
                        reorder_level
                    ))

                    imported_count += 1

                except (ValueError, TypeError, KeyError):
                    skipped_count += 1

            conn.commit()

            flash(
                f"{imported_count} products imported successfully. "
                f"{skipped_count} rows skipped."
            )

        except (UnicodeDecodeError, csv.Error):
            conn.rollback()
            flash("Unable to read the CSV file. Please check its format.")

        finally:
            conn.close()

        return redirect(url_for("products.list_products"))

    return redirect(url_for("products.list_products"))


# Add a new product
@products_bp.route("/products/add", methods=["GET", "POST"])
@admin_required
def add_product():

    conn = get_db_connection()

    suppliers = conn.execute(
        "SELECT * FROM suppliers ORDER BY supplier_name"
    ).fetchall()

    if request.method == "POST":

        try:
            product_name = request.form["product_name"].strip()
            category = request.form["category"].strip()
            price = float(request.form["price"])
            quantity = int(request.form["quantity"])
            supplier_id = request.form.get("supplier_id") or None
            expiry_date = request.form.get("expiry_date") or None
            reorder_level = int(request.form["reorder_level"])

            if not product_name or not category:
                raise ValueError()

            if not math.isfinite(price):
                raise ValueError()

            if price < 0 or quantity < 0 or reorder_level < 0:
                raise ValueError()

            conn.execute("""
                INSERT INTO products
                (
                    product_name, category, price, quantity,
                    supplier_id, expiry_date, reorder_level
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                product_name, category, price, quantity,
                supplier_id, expiry_date, reorder_level
            ))

            conn.commit()
            flash("Product added successfully!")
            return redirect(url_for("products.list_products"))

        except (ValueError, TypeError, KeyError):
            flash("Please enter valid product details.")

        finally:
            conn.close()

        return redirect(url_for("products.add_product"))

    conn.close()

    return render_template(
        "products/form.html",
        product=None,
        suppliers=suppliers,
        page_title="Add New Product"
    )


# Edit an existing product
@products_bp.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):

    conn = get_db_connection()

    product = conn.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()

    if product is None:
        conn.close()
        flash("Product not found.")
        return redirect(url_for("products.list_products"))

    suppliers = conn.execute(
        "SELECT * FROM suppliers ORDER BY supplier_name"
    ).fetchall()

    if request.method == "POST":

        try:
            product_name = request.form["product_name"].strip()
            category = request.form["category"].strip()
            price = float(request.form["price"])
            quantity = int(request.form["quantity"])
            supplier_id = request.form.get("supplier_id") or None
            expiry_date = request.form.get("expiry_date") or None
            reorder_level = int(request.form["reorder_level"])

            if not product_name or not category:
                raise ValueError()

            if not math.isfinite(price):
                raise ValueError()

            if price < 0 or quantity < 0 or reorder_level < 0:
                raise ValueError()

            conn.execute("""
                UPDATE products
                SET
                    product_name = ?,
                    category = ?,
                    price = ?,
                    quantity = ?,
                    supplier_id = ?,
                    expiry_date = ?,
                    reorder_level = ?
                WHERE id = ?
            """, (
                product_name, category, price, quantity,
                supplier_id, expiry_date, reorder_level, product_id
            ))

            conn.commit()
            flash("Product updated successfully!")
            return redirect(url_for("products.list_products"))

        except (ValueError, TypeError, KeyError):
            flash("Please enter valid product details.")

        finally:
            conn.close()

        return redirect(
            url_for("products.edit_product", product_id=product_id)
        )

    conn.close()

    return render_template(
        "products/form.html",
        product=product,
        suppliers=suppliers,
        page_title="Edit Product"
    )


# Delete a product
@products_bp.route("/products/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):

    conn = get_db_connection()

    try:
        conn.execute(
            "DELETE FROM products WHERE id = ?", (product_id,)
        )

        conn.commit()
        flash("Product deleted successfully!")

    except Exception:
        conn.rollback()
        flash("This product cannot be deleted because it is linked to a sale.")

    finally:
        conn.close()

    return redirect(url_for("products.list_products"))