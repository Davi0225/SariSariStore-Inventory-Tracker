# storage.py
# Database handling: saving and loading records with SQLite.
# SQLite is built into Python (module `sqlite3`), so nothing needs installing.
# All data lives in one file, store.db, with two related tables:
#
#   products (product_id PK, name UNIQUE, price, stock)
#       1 ---- many
#   sales    (sale_id PK, sale_date, product_id FK, qty, total)

import os
import sqlite3
from contextlib import closing

DB_FILE = "store.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL UNIQUE COLLATE NOCASE CHECK (length(trim(name)) > 0),
    price      REAL    NOT NULL CHECK (price > 0),
    stock      INTEGER NOT NULL CHECK (stock >= 0)
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_date  TEXT    NOT NULL,
    product_id INTEGER NOT NULL REFERENCES products (product_id),
    qty        INTEGER NOT NULL CHECK (qty > 0),
    total      REAL    NOT NULL CHECK (total >= 0)
);
"""


def connect(filename=DB_FILE):
    """Open the database (creating the file and tables on the first run)."""
    is_new = not os.path.exists(filename)
    conn = sqlite3.connect(filename)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    if is_new and filename == DB_FILE:
        import_old_text_files(conn)
    return conn


def load_products(filename=DB_FILE):
    """Read all products from the database.

    Returns a tuple: (products dictionary, 0). The second value used to count
    bad lines in the old text file; the database rejects bad data when it is
    saved, so there is never anything to skip. It is kept so the rest of the
    program works unchanged.
    """
    with closing(connect(filename)) as conn:
        rows = conn.execute(
            "SELECT name, price, stock FROM products ORDER BY product_id").fetchall()
    return {name: {"price": price, "stock": stock} for name, price, stock in rows}, 0


def save_products(products, filename=DB_FILE):
    """Save every product (new ones are inserted, existing ones are updated)."""
    with closing(connect(filename)) as conn, conn:   # `with conn` = one transaction
        conn.executemany(
            "INSERT INTO products (name, price, stock) VALUES (?, ?, ?) "
            "ON CONFLICT (name) DO UPDATE SET price = excluded.price, "
            "stock = excluded.stock",
            [(name, item["price"], item["stock"]) for name, item in products.items()])


def load_sales(filename=DB_FILE):
    """Read all sales. Returns (sales list, 0), like load_products."""
    with closing(connect(filename)) as conn:
        rows = conn.execute(
            "SELECT s.sale_date, p.name, s.qty, s.total "
            "FROM sales s JOIN products p ON p.product_id = s.product_id "
            "ORDER BY s.sale_id").fetchall()
    return [{"date": d, "name": n, "qty": q, "total": t} for d, n, q, t in rows], 0


def append_sale(sale, filename=DB_FILE):
    """Add one sale. The product must already exist (it is saved first)."""
    with closing(connect(filename)) as conn, conn:
        conn.execute(
            "INSERT INTO sales (sale_date, product_id, qty, total) "
            "VALUES (?, (SELECT product_id FROM products WHERE name = ?), ?, ?)",
            (sale["date"], sale["name"], sale["qty"], sale["total"]))


# ----------------------------------------------------------------------
# One-time import of the old text files
# ----------------------------------------------------------------------
def _read_lines(filename):
    try:
        with open(filename, "r") as file:
            return [line.strip() for line in file if line.strip()]
    except FileNotFoundError:
        return []


def import_old_text_files(conn):
    """First run only: copy products.txt and sales.txt into the new database."""
    with conn:
        for line in _read_lines("products.txt"):
            parts = line.split("|")
            try:
                conn.execute("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
                             (parts[0], float(parts[1]), int(parts[2])))
            except (ValueError, IndexError, sqlite3.IntegrityError):
                continue  # skip bad or duplicate lines
        for line in _read_lines("sales.txt"):
            parts = line.split("|")
            try:
                conn.execute(
                    "INSERT INTO sales (sale_date, product_id, qty, total) "
                    "VALUES (?, (SELECT product_id FROM products WHERE name = ?), ?, ?)",
                    (parts[0], parts[1], int(parts[2]), float(parts[3])))
            except (ValueError, IndexError, sqlite3.IntegrityError):
                continue
