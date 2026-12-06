# main.py
# User interface: menu, input, and printing. Run this file to start the program.

from datetime import date

from inventory import (add_product, record_sale, restock, inventory_value,
                       low_stock_items, daily_summary, LOW_STOCK_LIMIT)
from storage import load_products, save_products, load_sales, append_sale

MENU = (
    "Add product",
    "View products",
    "Record sale",
    "Restock",
    "Low-stock alerts",
    "Daily sales report",
    "Exit",
)


def ask_number(message, kind=float):
    """Keep asking until the user types a valid number."""
    while True:
        try:
            return kind(input(message).strip())
        except ValueError:
            print("Please enter a valid number.")


def do_add_product(products):
    name = input("Product name: ")
    price = ask_number("Unit price: ", float)
    stock = ask_number("Starting stock: ", int)
    try:
        add_product(products, name, price, stock)
    except ValueError as error:
        print("Cannot add product:", error)
        return
    save_products(products)
    print(f"Added {name.strip()}.")


def do_view_products(products):
    if not products:
        print("No products yet.")
        return
    print(f"\n{'Product':<20}{'Price':>10}{'Stock':>8}")
    print("-" * 38)
    for name, item in products.items():
        print(f"{name:<20}{item['price']:>10.2f}{item['stock']:>8}")
    print("-" * 38)
    print(f"Total inventory value: {inventory_value(products):.2f}")


def do_record_sale(products):
    name = input("Product sold: ")
    quantity = ask_number("Quantity sold: ", int)
    try:
        real_name, total = record_sale(products, name, quantity)
    except ValueError as error:
        print("Sale not recorded:", error)
        return
    save_products(products)
    append_sale({"date": str(date.today()), "name": real_name,
                 "qty": quantity, "total": total})
    print(f"\n--- Sale ---\n{real_name} x {quantity}\nTotal: {total:.2f}")
    left = products[real_name]["stock"]
    if left <= LOW_STOCK_LIMIT:
        print(f"Warning: only {left} {real_name} left!")


def do_restock(products):
    name = input("Product to restock: ")
    quantity = ask_number("Quantity to add: ", int)
    try:
        new_stock = restock(products, name, quantity)
    except ValueError as error:
        print("Restock failed:", error)
        return
    save_products(products)
    print(f"Stock is now {new_stock}.")


def do_low_stock(products):
    low = low_stock_items(products)
    if not low:
        print("No low-stock items.")
        return
    print(f"Items with {LOW_STOCK_LIMIT} or less in stock:")
    for name, stock in low:
        print(f" - {name} ({stock} left)")


def do_daily_report():
    sales, skipped = load_sales()
    if skipped:
        print(f"Note: {skipped} bad line(s) in sales.txt were skipped.")
    today = str(date.today())
    count, total, best, best_qty = daily_summary(sales, today)
    if count == 0:
        print("No sales recorded today.")
        return
    print(f"\n--- Daily Sales Report ({today}) ---")
    print(f"Number of sales: {count}")
    print(f"Total sales: {total:.2f}")
    print(f"Best-selling item: {best} ({best_qty} sold)")


def main():
    products, skipped = load_products()
    if skipped:
        print(f"Note: {skipped} bad line(s) in products.txt were skipped.")
    while True:
        print("\n=== Sari-Sari Store Tracker ===")
        for number, label in enumerate(MENU, start=1):
            print(f"{number}. {label}")
        choice = input(f"Choose (1-{len(MENU)}): ").strip()

        if choice == "1":
            do_add_product(products)
        elif choice == "2":
            do_view_products(products)
        elif choice == "3":
            do_record_sale(products)
        elif choice == "4":
            do_restock(products)
        elif choice == "5":
            do_low_stock(products)
        elif choice == "6":
            do_daily_report()
        elif choice == "7":
            print("Records saved. Goodbye!")
            break
        else:
            print(f"Invalid choice. Please enter 1 to {len(MENU)}.")


if __name__ == "__main__":
    main()
