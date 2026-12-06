# inventory.py
# Business logic: validation and calculations. No input() or print() here,
# so these functions can be tested without typing anything.

LOW_STOCK_LIMIT = 5


def find_product(products, name):
    """Return the stored product name matching `name` (ignoring case), or None."""
    for stored_name in products:
        if stored_name.lower() == name.strip().lower():
            return stored_name
    return None


def add_product(products, name, price, stock):
    """Add a new product to the dictionary. Raises ValueError for bad data."""
    name = name.strip()
    if name == "":
        raise ValueError("Product name cannot be empty")
    if "|" in name:
        raise ValueError("Product name cannot contain the | symbol")
    if price <= 0:
        raise ValueError("Price must be greater than 0")
    if stock < 0:
        raise ValueError("Stock cannot be negative")
    if find_product(products, name) is not None:
        raise ValueError("Product already exists")
    products[name] = {"price": price, "stock": stock}


def sale_total(price, quantity):
    """Total amount of one sale."""
    return price * quantity


def record_sale(products, name, quantity):
    """Deduct stock for a sale. Returns a tuple: (product name, total amount)."""
    real_name = find_product(products, name)
    if real_name is None:
        raise ValueError("Product not found")
    if quantity < 1:
        raise ValueError("Quantity must be at least 1")
    item = products[real_name]
    if quantity > item["stock"]:
        raise ValueError(f"Not enough stock. Only {item['stock']} left")
    item["stock"] -= quantity
    return real_name, sale_total(item["price"], quantity)


def restock(products, name, quantity):
    """Add stock to an existing product. Returns the new stock level."""
    real_name = find_product(products, name)
    if real_name is None:
        raise ValueError("Product not found")
    if quantity < 1:
        raise ValueError("Quantity must be at least 1")
    products[real_name]["stock"] += quantity
    return products[real_name]["stock"]


def inventory_value(products):
    """Total value of everything in stock (price x stock for each product)."""
    return sum(item["price"] * item["stock"] for item in products.values())


def low_stock_items(products, limit=LOW_STOCK_LIMIT):
    """List of (name, stock) tuples for products at or below the limit."""
    return [(name, item["stock"]) for name, item in products.items()
            if item["stock"] <= limit]


def daily_summary(sales, day):
    """Summarize the sales made on `day`.

    Returns a tuple (number_of_sales, total_amount, best_seller, best_quantity).
    If there were no sales that day, best_seller is None.
    """
    todays = [sale for sale in sales if sale["date"] == day]
    if not todays:
        return 0, 0.0, None, 0
    total = sum(sale["total"] for sale in todays)
    quantities = {}
    for sale in todays:
        quantities[sale["name"]] = quantities.get(sale["name"], 0) + sale["qty"]
    best = max(quantities, key=quantities.get)
    return len(todays), total, best, quantities[best]
