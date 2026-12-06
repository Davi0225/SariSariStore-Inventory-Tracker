# storage.py
# File handling: saving and loading records using plain text files.

PRODUCT_FIELDS = ("name", "price", "stock")        # order of fields in products.txt
SALE_FIELDS = ("date", "name", "qty", "total")     # order of fields in sales.txt


def load_products(filename="products.txt"):
    """Read products from a text file.

    Returns a tuple: (products dictionary, number of bad lines skipped).
    A missing file gives an empty dictionary. A bad line is skipped and
    counted, and the rest of the file is still loaded.
    """
    products = {}
    skipped = 0
    try:
        with open(filename, "r") as file:
            for line in file:
                line = line.strip()
                if line == "":
                    continue
                parts = line.split("|")
                try:
                    if len(parts) != len(PRODUCT_FIELDS):
                        raise ValueError("wrong number of fields")
                    name, price, stock = parts[0], float(parts[1]), int(parts[2])
                    if name == "" or price <= 0 or stock < 0:
                        raise ValueError("invalid values")
                except ValueError:
                    skipped += 1
                    continue
                products[name] = {"price": price, "stock": stock}
    except FileNotFoundError:
        pass  # first run: no file yet, so start with no products
    return products, skipped


def save_products(products, filename="products.txt"):
    """Write all products to the file (mode 'w' replaces the old content)."""
    with open(filename, "w") as file:
        for name, item in products.items():
            file.write(f"{name}|{item['price']}|{item['stock']}\n")


def load_sales(filename="sales.txt"):
    """Read sales from a text file. Returns (sales list, bad lines skipped)."""
    sales = []
    skipped = 0
    try:
        with open(filename, "r") as file:
            for line in file:
                line = line.strip()
                if line == "":
                    continue
                parts = line.split("|")
                try:
                    if len(parts) != len(SALE_FIELDS):
                        raise ValueError("wrong number of fields")
                    sales.append({"date": parts[0], "name": parts[1],
                                  "qty": int(parts[2]), "total": float(parts[3])})
                except ValueError:
                    skipped += 1
    except FileNotFoundError:
        pass
    return sales, skipped


def append_sale(sale, filename="sales.txt"):
    """Add one sale to the end of the file (mode 'a' keeps old sales)."""
    with open(filename, "a") as file:
        file.write(f"{sale['date']}|{sale['name']}|{sale['qty']}|{sale['total']}\n")
