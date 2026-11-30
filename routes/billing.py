
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from database import get_db_connection
from functools import wraps
from datetime import datetime

billing_bp = Blueprint("billing", __name__)


def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return route_function(*args, **kwargs)
    return wrapper


@billing_bp.route("/billing")
@login_required
def billing_page():
    conn = get_db_connection()

    products = conn.execute("""
        SELECT * FROM products
        WHERE quantity > 0
        ORDER BY product_name
    """).fetchall()

    conn.close()

    cart = session.get("cart", [])

    return render_template(
        "billing/billing.html",
        products=products,
        cart=cart
    )


@billing_bp.route("/billing/add", methods=["POST"])
@login_required
def add_to_cart():
    product_id = request.form.get("product_id")
    quantity = request.form.get("quantity")

    try:
        product_id = int(product_id)
        quantity = int(quantity)

        if quantity <= 0:
            raise ValueError

    except (ValueError, TypeError):
        flash("Please enter a valid product and quantity.")
        return redirect(url_for("billing.billing_page"))

    conn = get_db_connection()

    product = conn.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()

    conn.close()

    if product is None:
        flash("Product not found.")
        return redirect(url_for("billing.billing_page"))

    cart = session.get("cart", [])

    existing_quantity = sum(
        item["quantity"] for item in cart
        if item["product_id"] == product_id
    )

    if existing_quantity + quantity > product["quantity"]:
        flash("Not enough stock available.")
        return redirect(url_for("billing.billing_page"))

    cart_item = next(
        (item for item in cart if item["product_id"] == product_id),
        None
    )

    if cart_item:
        cart_item["quantity"] += quantity
    else:
        cart.append({
            "product_id": product_id,
            "product_name": product["product_name"],
            "price": product["price"],
            "quantity": quantity
        })

    session["cart"] = cart
    session.modified = True

    flash("Product added to bill.")
    return redirect(url_for("billing.billing_page"))


@billing_bp.route("/billing/remove/<int:product_id>", methods=["POST"])
@login_required
def remove_from_cart(product_id):
    cart = session.get("cart", [])

    cart = [
        item for item in cart
        if item["product_id"] != product_id
    ]

    session["cart"] = cart
    session.modified = True

    flash("Product removed from bill.")
    return redirect(url_for("billing.billing_page"))


@billing_bp.route("/billing/checkout", methods=["POST"])
@login_required
def checkout():
    cart = session.get("cart", [])

    if not cart:
        flash("Your bill is empty.")
        return redirect(url_for("billing.billing_page"))

    try:
        discount = float(request.form.get("discount", 0))

        if discount < 0 or discount > 100:
            raise ValueError

    except (ValueError, TypeError):
        flash("Enter a valid discount percentage.")
        return redirect(url_for("billing.billing_page"))

    conn = get_db_connection()

    try:
        conn.execute("BEGIN")

        total_amount = 0
        verified_items = []

        for item in cart:
            product = conn.execute(
                "SELECT * FROM products WHERE id = ?",
                (item["product_id"],)
            ).fetchone()

            if product is None:
                raise ValueError("A product in the bill no longer exists.")

            quantity = int(item["quantity"])

            if quantity <= 0 or quantity > product["quantity"]:
                raise ValueError(
                    f"Insufficient stock for {product['product_name']}."
                )

            price = float(product["price"])
            subtotal = price * quantity
            total_amount += subtotal

            verified_items.append({
                "product_id": product["id"],
                "quantity": quantity,
                "price": price,
                "subtotal": subtotal
            })

        discount_amount = total_amount * discount / 100
        final_amount = total_amount - discount_amount

        cursor = conn.execute("""
            INSERT INTO sales
            (user_id, sale_date, total_amount, discount, final_amount)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total_amount,
            discount_amount,
            final_amount
        ))

        sale_id = cursor.lastrowid

        for item in verified_items:
            conn.execute("""
                INSERT INTO sale_items
                (sale_id, product_id, quantity, price, subtotal)
                VALUES (?, ?, ?, ?, ?)
            """, (
                sale_id,
                item["product_id"],
                item["quantity"],
                item["price"],
                item["subtotal"]
            ))

            conn.execute("""
                UPDATE products
                SET quantity = quantity - ?
                WHERE id = ?
            """, (
                item["quantity"],
                item["product_id"]
            ))

        conn.commit()

        session["cart"] = []
        session.modified = True

        flash(f"Sale completed successfully! Bill number: {sale_id}")
        return redirect(url_for("billing.billing_page"))

    except Exception as error:
        conn.rollback()
        flash(str(error))
        return redirect(url_for("billing.billing_page"))

    finally:
        conn.close()
