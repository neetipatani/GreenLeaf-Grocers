
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database import get_db_connection
from functools import wraps

suppliers_bp = Blueprint("suppliers", __name__)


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


@suppliers_bp.route("/suppliers")
@admin_required
def list_suppliers():
    conn = get_db_connection()

    suppliers = conn.execute("""
        SELECT * FROM suppliers
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "suppliers/list.html",
        suppliers=suppliers
    )


@suppliers_bp.route("/suppliers/add", methods=["GET", "POST"])
@admin_required
def add_supplier():

    if request.method == "POST":
        supplier_name = request.form["supplier_name"].strip()
        contact_number = request.form["contact_number"].strip()
        email = request.form["email"].strip()
        address = request.form["address"].strip()

        if not supplier_name:
            flash("Supplier name is required.")
            return redirect(url_for("suppliers.add_supplier"))

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO suppliers
            (supplier_name, contact_number, email, address)
            VALUES (?, ?, ?, ?)
        """, (
            supplier_name,
            contact_number,
            email,
            address
        ))

        conn.commit()
        conn.close()

        flash("Supplier added successfully!")
        return redirect(url_for("suppliers.list_suppliers"))

    return render_template(
        "suppliers/form.html",
        supplier=None,
        page_title="Add New Supplier"
    )


@suppliers_bp.route("/suppliers/edit/<int:supplier_id>", methods=["GET", "POST"])
@admin_required
def edit_supplier(supplier_id):

    conn = get_db_connection()

    supplier = conn.execute(
        "SELECT * FROM suppliers WHERE id = ?",
        (supplier_id,)
    ).fetchone()

    if supplier is None:
        conn.close()
        flash("Supplier not found.")
        return redirect(url_for("suppliers.list_suppliers"))

    if request.method == "POST":

        supplier_name = request.form["supplier_name"].strip()
        contact_number = request.form["contact_number"].strip()
        email = request.form["email"].strip()
        address = request.form["address"].strip()

        if not supplier_name:
            conn.close()
            flash("Supplier name is required.")
            return redirect(
                url_for("suppliers.edit_supplier", supplier_id=supplier_id)
            )

        conn.execute("""
            UPDATE suppliers
            SET supplier_name = ?,
                contact_number = ?,
                email = ?,
                address = ?
            WHERE id = ?
        """, (
            supplier_name,
            contact_number,
            email,
            address,
            supplier_id
        ))

        conn.commit()
        conn.close()

        flash("Supplier updated successfully!")
        return redirect(url_for("suppliers.list_suppliers"))

    conn.close()

    return render_template(
        "suppliers/form.html",
        supplier=supplier,
        page_title="Edit Supplier"
    )


@suppliers_bp.route("/suppliers/delete/<int:supplier_id>", methods=["POST"])
@admin_required
def delete_supplier(supplier_id):

    conn = get_db_connection()

    try:
        conn.execute(
            "DELETE FROM suppliers WHERE id = ?",
            (supplier_id,)
        )
        conn.commit()
        flash("Supplier deleted successfully!")

    except Exception:
        conn.rollback()
        flash("This supplier cannot be deleted because products may be linked to it.")

    finally:
        conn.close()

    return redirect(url_for("suppliers.list_suppliers"))
