
import sys
from pathlib import Path
import pytest

# Add the main project folder to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


def test_home_page_redirects_to_login(client):
    response = client.get("/")
    assert response.status_code == 302


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302


def test_login_page_opens(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_register_page_opens(client):
    response = client.get("/register")
    assert response.status_code == 200


def test_products_requires_login(client):
    response = client.get("/products")
    assert response.status_code == 302


def test_billing_requires_login(client):
    response = client.get("/billing")
    assert response.status_code == 302


def test_products_page_opens_after_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/products")
    assert response.status_code == 200


def test_suppliers_requires_login(client):
    response = client.get("/suppliers")
    assert response.status_code == 302


def test_inventory_requires_login(client):
    response = client.get("/inventory")
    assert response.status_code == 302


def test_reports_requires_login(client):
    response = client.get("/reports")
    assert response.status_code == 302


def test_suppliers_page_opens_after_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/suppliers")
    assert response.status_code == 200


def test_inventory_page_opens_after_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/inventory")
    assert response.status_code == 200


def test_reports_page_opens_after_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/reports")
    assert response.status_code == 200


def test_billing_page_opens_after_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/billing")
    assert response.status_code == 200


def test_cashier_cannot_access_products(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["username"] = "testcashier"
        session["role"] = "cashier"

    response = client.get("/products")

    assert response.status_code == 302


def test_cashier_cannot_access_suppliers(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["username"] = "testcashier"
        session["role"] = "cashier"

    response = client.get("/suppliers")

    assert response.status_code == 302


def test_cashier_cannot_access_reports(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["username"] = "testcashier"
        session["role"] = "cashier"

    response = client.get("/reports")

    assert response.status_code == 302


def test_cashier_can_access_billing(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["username"] = "testcashier"
        session["role"] = "cashier"

    response = client.get("/billing")

    assert response.status_code == 200
