
import tkinter as tk
from datetime import date

from inventory import (add_product, record_sale, restock, inventory_value,
                       low_stock_items, daily_summary, LOW_STOCK_LIMIT)
from storage import load_products, save_products, load_sales, append_sale

BG = "#FFF6EC"
CARD = "#FFFFFF"
CARD_BORDER = "#F0DCC6"
FIELD = "#FFF6EC"
INK = "#2B2D42"
MUTED = "#8A8FA3"
PRIMARY = "#FF6B35"
SECONDARY = "#2EC4B6"
EXIT_RED = "#EF476F"
SOFT = "#EFE3D3"
SELECT = "#FFE0CC"
TERM_TEXT = "#F4F1EA"
TERM_TITLE = "#FFD166"
GOOD = "#06D6A0"
BAD = "#FF7A90"
WARN = "#972401"

PESO = "\u20b1"


def shade(color, factor):
    """Lighten (factor > 1) or darken (factor < 1) a #rrggbb color."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    r, g, b = (min(255, int(v * factor)) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


class FlatButton(tk.Label):
    """A flat button with a hover effect (looks the same on every OS)."""

    def __init__(self, parent, text, color, command, fg="white",
                 size=10, padx=16, pady=9):
        super().__init__(parent, text=text, bg=color, fg=fg, cursor="hand2",
                         font=("Segoe UI", size, "bold"), padx=padx, pady=pady)
        self.color = color
        self.command = command
        self.bind("<Enter>", lambda e: self.configure(bg=shade(self.color, 1.18)))
        self.bind("<Leave>", lambda e: self.configure(bg=self.color))
        self.bind("<ButtonPress-1>", lambda e: self.configure(bg=shade(self.color, 0.8)))
        self.bind("<ButtonRelease-1>", self.clicked)

    def clicked(self, event):
        self.configure(bg=shade(self.color, 1.18))
        inside = 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height()
        if inside:
            self.command()


class TrackerApp:
    def __init__(self, root):
        self.root = root
        self.products, skipped = load_products()

        root.title("Sari-Sari Store Tracker")
        root.geometry("920x540")
        root.minsize(780, 460)
        root.configure(bg=BG)

        outer = tk.Frame(root, bg=BG)
        outer.pack(fill="both", expand=True, padx=8, pady=8)

        self.build_header(outer)
        self.build_status_bar(outer)
        self.build_body(outer)

        self.root.bind_all("<Button-1>", self.clear_selection_on_outside_click, add="+")

        self.refresh()
        self.welcome()
        if skipped:
            self.write(f"\n\nNote: {skipped} bad line(s) in products.txt were skipped.",
                       "warn")

    def build_header(self, parent):
        header = tk.Frame(parent, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 8))

        left = tk.Frame(header, bg=BG)
        left.pack(side="left")
        FlatButton(left, "\u2715  Exit", EXIT_RED, self.exit_app
                   ).pack(side="left", padx=(0, 8))
        FlatButton(left, "\u2630  Reports", SECONDARY, self.open_reports,
                   fg=INK).pack(side="left")

        self.reports_button = left.winfo_children()[-1]
        self.reports_menu = tk.Menu(self.root, tearoff=0, bg=CARD, fg=INK,
                                    activebackground=SECONDARY, activeforeground=INK,
                                    font=("Segoe UI", 10), bd=0)
        self.reports_menu.add_command(label="View all products", command=self.view_all)
        self.reports_menu.add_command(label="Low-stock alerts", command=self.low_stock)
        self.reports_menu.add_command(label="Daily sales report", command=self.daily_report)

        right = tk.Frame(header, bg=BG)
        right.pack(side="right")
        FlatButton(right, "\uff0b  Add Product", PRIMARY, self.do_add).pack(side="left", padx=4)
        FlatButton(right, "\U0001F6D2  Record Sale", PRIMARY, self.do_sale).pack(side="left", padx=4)
        FlatButton(right, "\u21bb  Restock", PRIMARY, self.do_restock).pack(side="left", padx=4)

        title = tk.Frame(header, bg=BG)
        title.pack(side="left", expand=True)
        tk.Label(title, text="SARI-SARI ", bg=BG, fg=INK,
                 font=("Segoe UI", 16, "bold")).pack(side="left")
        tk.Label(title, text="STORE", bg=BG, fg=PRIMARY,
                 font=("Segoe UI", 16, "bold")).pack(side="left")

    def build_status_bar(self, parent):
        self.status = tk.Label(parent, text="", bg=BG, fg=MUTED, anchor="w",
                               font=("Segoe UI", 9))
        self.status.pack(side="bottom", fill="x", padx=18, pady=(0, 10))

    def build_body(self, parent):
        body = tk.Frame(parent, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=4)
        body.columnconfigure(0, weight=0, minsize=260)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        list_box = tk.Frame(body, bg=CARD, highlightbackground=CARD_BORDER,
                            highlightcolor=CARD_BORDER, highlightthickness=2)
        list_box.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        top = tk.Frame(list_box, bg=CARD)
        top.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(top, text="Available products", bg=CARD, fg=INK,
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        self.count_label = tk.Label(top, text="", bg=CARD, fg=PRIMARY,
                                    font=("Segoe UI", 9))
        self.count_label.pack(side="right")
        tk.Label(list_box, text="Click for details \u2022 double-click to sell",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 8),
                 anchor="w").pack(fill="x", padx=12)

        self.search_var = tk.StringVar()
        search = tk.Frame(list_box, bg=FIELD, highlightthickness=1,
                          highlightbackground=CARD_BORDER, highlightcolor=PRIMARY)
        search.pack(fill="x", padx=12, pady=(8, 2))
        tk.Label(search, text="\U0001F50D", bg=FIELD, fg=MUTED,
                 font=("Segoe UI", 10)).pack(side="left", padx=(8, 0))
        self.search_entry = tk.Entry(search, textvariable=self.search_var,
                                     bg=FIELD, fg=INK, insertbackground=INK,
                                     relief="flat", font=("Segoe UI", 11),
                                     highlightthickness=0)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=6, ipady=5)
        clear = tk.Label(search, text="\u2715", bg=FIELD, fg=MUTED,
                         cursor="hand2", font=("Segoe UI", 10, "bold"))
        clear.pack(side="right", padx=(0, 8))
        clear.bind("<Button-1>", lambda e: self.clear_search())
        self.search_entry.bind("<Escape>", lambda e: self.clear_search())
        self.search_entry.bind("<Return>", self.search_enter)

        inner = tk.Frame(list_box, bg=CARD)
        inner.pack(fill="both", expand=True, padx=6, pady=8)
        self.listbox = tk.Listbox(inner, bg=CARD, fg=INK, bd=0,
                                  highlightthickness=0, font=("Segoe UI", 12),
                                  activestyle="none", selectbackground=SELECT,
                                  selectforeground=INK, exportselection=False)
        scroll = tk.Scrollbar(inner, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        self.listbox.bind("<Double-Button-1>", lambda e: self.do_sale())
        self.search_var.trace_add("write", lambda *args: self.refresh())

        term_box = tk.Frame(body, bg=INK, highlightbackground=INK,
                            highlightcolor=INK, highlightthickness=2)
        term_box.grid(row=0, column=1, sticky="nsew")
        self.terminal = tk.Text(term_box, bg=INK, fg=TERM_TEXT, bd=0,
                                highlightthickness=0, wrap="word",
                                font=("Consolas", 11), padx=18, pady=14,
                                state="disabled", spacing1=2, spacing3=2)
        scroll2 = tk.Scrollbar(term_box, command=self.terminal.yview)
        self.terminal.configure(yscrollcommand=scroll2.set)
        scroll2.pack(side="right", fill="y")
        self.terminal.pack(side="left", fill="both", expand=True)

        self.terminal.tag_configure("title", foreground=TERM_TITLE,
                                    font=("Segoe UI", 15, "bold"))
        self.terminal.tag_configure("good", foreground=GOOD, font=("Segoe UI", 15, "bold"))
        self.terminal.tag_configure("bad", foreground=BAD, font=("Segoe UI", 15, "bold"))
        self.terminal.tag_configure("warn", foreground=WARN)
        self.terminal.tag_configure("muted", foreground="#B8BCCB")

    def show(self, title, body="", tone="title"):
        """Replace everything in the yellow terminal box."""
        self.terminal.configure(state="normal")
        self.terminal.delete("1.0", "end")
        self.terminal.insert("end", title + "\n", tone)
        if body:
            self.terminal.insert("end", "\n" + body)
        self.terminal.configure(state="disabled")

    def write(self, text, tag=None):
        """Add text to the end of the terminal box."""
        self.terminal.configure(state="normal")
        self.terminal.insert("end", text, tag or ())
        self.terminal.configure(state="disabled")

    def welcome(self):
        self.show("Welcome!",
                  "Search or pick a product on the left to see its price and stock.\n"
                  "Use the orange buttons to add, sell or restock.\n"
                  "Open Reports for the full product table, low-stock\n"
                  "alerts, and today's sales.")

    def refresh(self):
        """Redraw the product list (available items only) and the status bar."""
        query = self.search_var.get().strip().lower()
        self.listbox.delete(0, "end")
        for name, item in self.products.items():
            if item["stock"] > 0 and query in name.lower():
                self.listbox.insert("end", name)
        label = "found" if query else "in stock"
        self.count_label.configure(text=f"{self.listbox.size()} {label}")
        low = len(low_stock_items(self.products))
        self.status.configure(
            text=f"Products: {len(self.products)}   \u2022   "
                 f"Low stock: {low}   \u2022   "
                 f"Inventory value: {PESO}{inventory_value(self.products):,.2f}")

    def clear_search(self):
        self.search_var.set("")
        self.search_entry.focus_set()

    def search_enter(self, _event=None):
        """Enter in the search box: select the first match and show it."""
        if self.listbox.size() == 0:
            self.show("No match",
                      f"No available product matches "
                      f"\"{self.search_var.get().strip()}\".", "warn")
            return
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(0)
        self.on_select()

    def clear_selection_on_outside_click(self, event):
        widget = event.widget
        while widget is not None:
            if widget == self.listbox:
                return
            widget = getattr(widget, "master", None)
        self.listbox.selection_clear(0, tk.END)

    def selected_name(self):
        picked = self.listbox.curselection()
        return self.listbox.get(picked[0]) if picked else None

    def on_select(self, _event=None):
        name = self.selected_name()
        if name is None:
            return
        item = self.products[name]
        self.show(name,
                  f"Price : {PESO}{item['price']:,.2f}\n"
                  f"Stock : {item['stock']}\n"
                  f"Value : {PESO}{item['price'] * item['stock']:,.2f}")
        if item["stock"] <= LOW_STOCK_LIMIT:
            self.write(f"\n\nLow stock! Only {item['stock']} left.", "warn")

    def form(self, title, fields, submit_text, color):
        """Show a form. `fields` is a list of (key, label, kind, initial).

        kind is str, float or int. Returns a dict of values, or None if
        the user cancels.
        """
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=CARD)
        win.resizable(False, False)
        win.transient(self.root)

        tk.Label(win, text=title, bg=CARD, fg=color,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=22, pady=(18, 8))

        entries = {}
        for key, label, kind, initial in fields:
            tk.Label(win, text=label, bg=CARD, fg=MUTED,
                     font=("Segoe UI", 9)).pack(anchor="w", padx=22)
            entry = tk.Entry(win, bg=FIELD, fg=INK, insertbackground=INK,
                             relief="flat", font=("Segoe UI", 11), width=30,
                             highlightthickness=1, highlightbackground=CARD_BORDER,
                             highlightcolor=color)
            entry.insert(0, initial)
            entry.pack(padx=22, pady=(2, 10), ipady=5, fill="x")
            entries[key] = (entry, label, kind)

        error = tk.Label(win, text="", bg=CARD, fg=EXIT_RED, font=("Segoe UI", 9),
                         wraplength=300, justify="left")
        error.pack(anchor="w", padx=22)

        result = {}

        def submit(_event=None):
            values = {}
            for key, (entry, label, kind) in entries.items():
                raw = entry.get().strip()
                if raw == "":
                    error.configure(text=f"{label} is required.")
                    entry.focus_set()
                    return
                try:
                    values[key] = kind(raw)
                except ValueError:
                    needed = "a whole number" if kind is int else "a number"
                    error.configure(text=f"{label} must be {needed}.")
                    entry.focus_set()
                    return
            result.update(values)
            win.destroy()

        buttons = tk.Frame(win, bg=CARD)
        buttons.pack(fill="x", padx=22, pady=(8, 18))
        FlatButton(buttons, submit_text, color, submit,
                   padx=18, pady=7).pack(side="right")
        FlatButton(buttons, "Cancel", SOFT, win.destroy, fg=INK, padx=14,
                   pady=7).pack(side="right", padx=8)

        win.bind("<Return>", submit)
        win.bind("<Escape>", lambda e: win.destroy())

        win.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - win.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - win.winfo_height()) // 2
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")

        first_entry = entries[fields[0][0]][0]

        for key, label, kind, initial in fields:
            if initial == "":
                entries[key][0].focus_set()
                break
        else:
            first_entry.focus_set()
        win.grab_set()
        self.root.wait_window(win)
        return result or None

    def do_add(self):
        data = self.form("Add product",
                         [("name", "Product name", str, ""),
                          ("price", f"Unit price ({PESO})", float, ""),
                          ("stock", "Starting stock", int, "")],
                         "Add", PRIMARY)
        if data is None:
            return
        try:
            add_product(self.products, data["name"], data["price"], data["stock"])
        except ValueError as error:
            self.show("Cannot add product", str(error), "bad")
            return
        save_products(self.products)
        self.refresh()
        self.show("Product added",
                  f"{data['name'].strip()}\n"
                  f"Price : {PESO}{data['price']:,.2f}\n"
                  f"Stock : {data['stock']}", "good")

    def do_sale(self):
        data = self.form("Record sale",
                         [("name", "Product sold", str, self.selected_name() or ""),
                          ("qty", "Quantity sold", int, "1")],
                         "Sell", PRIMARY)
        if data is None:
            return
        try:
            real_name, total = record_sale(self.products, data["name"], data["qty"])
        except ValueError as error:
            self.show("Sale not recorded", str(error), "bad")
            return
        save_products(self.products)
        append_sale({"date": str(date.today()), "name": real_name,
                     "qty": data["qty"], "total": total})
        self.refresh()
        left = self.products[real_name]["stock"]
        self.show("Sale recorded",
                  f"{real_name} x {data['qty']}\n"
                  f"Total : {PESO}{total:,.2f}", "good")
        if left <= LOW_STOCK_LIMIT:
            self.write(f"\n\nWarning: only {left} {real_name} left!", "warn")

    def do_restock(self):
        data = self.form("Restock",
                         [("name", "Product to restock", str, self.selected_name() or ""),
                          ("qty", "Quantity to add", int, "")],
                         "Restock", PRIMARY)
        if data is None:
            return
        try:
            new_stock = restock(self.products, data["name"], data["qty"])
        except ValueError as error:
            self.show("Restock failed", str(error), "bad")
            return
        save_products(self.products)
        self.refresh()
        self.show("Restocked", f"{data['name'].strip()} stock is now {new_stock}.", "good")

    def open_reports(self):
        button = self.reports_button
        self.reports_menu.tk_popup(button.winfo_rootx(),
                                   button.winfo_rooty() + button.winfo_height())

    def view_all(self):
        if not self.products:
            self.show("All products", "No products yet.")
            return
        lines = [f"{'Product':<20}{'Price':>10}{'Stock':>8}", "-" * 38]
        for name, item in self.products.items():
            lines.append(f"{name[:19]:<20}{item['price']:>10,.2f}{item['stock']:>8}")
        lines.append("-" * 38)
        lines.append(f"Total inventory value: {PESO}{inventory_value(self.products):,.2f}")
        self.show("All products", "\n".join(lines))

    def low_stock(self):
        low = low_stock_items(self.products)
        if not low:
            self.show("Low-stock alerts", "No low-stock items. Nice!", "good")
            return
        lines = [f"Items with {LOW_STOCK_LIMIT} or less in stock:", ""]
        lines += [f" \u2022 {name}  ({stock} left)" for name, stock in low]
        self.show("Low-stock alerts", "\n".join(lines), "warn")

    def daily_report(self):
        sales, skipped = load_sales()
        today = str(date.today())
        count, total, best, best_qty = daily_summary(sales, today)
        title = f"Daily Sales Report"
        if count == 0:
            self.show(title, f"{today}\n\nNo sales recorded today.")
        else:
            self.show(title,
                      f"{today}\n\n"
                      f"Number of sales   : {count}\n"
                      f"Total sales       : {PESO}{total:,.2f}\n"
                      f"Best-selling item : {best} ({best_qty} sold)")
        if skipped:
            self.write(f"\n\nNote: {skipped} bad line(s) in sales.txt were skipped.", "warn")

    def exit_app(self):
        self.root.destroy()


def main():
    root = tk.Tk()
    TrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
