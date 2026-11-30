
import sqlite3
import pytest


@pytest.fixture
def test_db(tmp_path):
    """Create a separate temporary database for testing."""

    db_path = tmp_path / "test_greenleaf.db"

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    conn.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'cashier'))
        );

        CREATE TABLE suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_name TEXT NOT NULL,
            contact_number TEXT,
            email TEXT,
            address TEXT
        );

        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            supplier_id INTEGER,
            expiry_date TEXT,
            reorder_level INTEGER NOT NULL DEFAULT 10
        );

        CREATE TABLE sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            sale_date TEXT NOT NULL,
            total_amount REAL NOT NULL,
            discount REAL DEFAULT 0,
            final_amount REAL NOT NULL
        );

        CREATE TABLE sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            subtotal REAL NOT NULL
        );
    """)

    yield conn

    conn.close()


def test_database_connection(test_db):
    assert test_db is not None


def test_all_tables_exist(test_db):
    tables = test_db.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table'
    """).fetchall()

    table_names = [row["name"] for row in tables]

    assert "users" in table_names
    assert "suppliers" in table_names
    assert "products" in table_names
    assert "sales" in table_names
    assert "sale_items" in table_names


def test_add_user(test_db):
    test_db.execute("""
        INSERT INTO users (username, password, role)
        VALUES (?, ?, ?)
    """, ("testadmin", "hashed_password", "admin"))

    test_db.commit()

    user = test_db.execute(
        "SELECT * FROM users WHERE username = ?",
        ("testadmin",)
    ).fetchone()

    assert user is not None
    assert user["role"] == "admin"


def test_add_product(test_db):
    test_db.execute("""
        INSERT INTO products
        (product_name, category, price, quantity)
        VALUES (?, ?, ?, ?)
    """, ("Test Rice", "Grains", 100, 20))

    test_db.commit()

    product = test_db.execute(
        "SELECT * FROM products WHERE product_name = ?",
        ("Test Rice",)
    ).fetchone()

    assert product is not None
    assert product["price"] == 100
    assert product["quantity"] == 20


def test_duplicate_username_not_allowed(test_db):
    test_db.execute("""
        INSERT INTO users (username, password, role)
        VALUES (?, ?, ?)
    """, ("admin", "password123", "admin"))

    with pytest.raises(sqlite3.IntegrityError):
        test_db.execute("""
            INSERT INTO users (username, password, role)
            VALUES (?, ?, ?)
        """, ("admin", "anotherpassword", "cashier"))
