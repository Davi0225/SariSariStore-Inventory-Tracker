import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import ttk

from inventory import (add_product, record_sale, restock, inventory_value,
                       low_stock_items, daily_summary, LOW_STOCK_LIMIT)
from storage import load_products, save_products, load_sales, append_sale

# ---- colors: indigo sidebar + clean white cards ----
SIDEBAR = "#4338CA"
SIDEBAR_HOVER = "#5348DB"
SIDEBAR_TEXT = "#E0E7FF"
BG = "#F4F5FB"          # page background
CARD = "#FFFFFF"
CARD_BORDER = "#E4E6F2"
FIELD = "#F4F5FB"       # input fields
INK = "#1E1B4B"         # main text / dark terminal background
MUTED = "#8A8FA8"
PRIMARY = "#5B4BDB"     # main buttons, today's bar
PRIMARY_SOFT = "#C7C2F7"
EXIT_RED = "#EF476F"
SOFT = "#ECEEF7"        # cancel buttons, toggle background
SELECT = "#E8E5FF"      # selected row
TERM_TEXT = "#EDEBFF"
TERM_TITLE = "#FFD166"
GOOD = "#06D6A0"
BAD = "#FF7A90"
WARN = "#FFB703"
WARN_DARK = "#D97706"
GOOD_DARK = "#059669"

PESO = "\u20b1"


def shade(color, factor):
    """Lighten (factor > 1) or darken (factor < 1) a #rrggbb color."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    r, g, b = (min(255, int(v * factor)) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


# ----------------------------------------------------------------------
# Small reusable widgets
# ----------------------------------------------------------------------
class FlatButton(tk.Label):
    """A flat button with a hover effect (looks the same on every OS)."""

    def __init__(self, parent, text, color, command, fg="white",
                 size=10, padx=16, pady=9):
        super().__init__(parent, text=text, bg=color, fg=fg, cursor="hand2",
                         font=("Segoe UI", size, "bold"), padx=padx, pady=pady)
        self.color = color
        self.command = command
        self.bind("<Enter>", lambda e: self.configure(bg=shade(self.color, 1.12)))
        self.bind("<Leave>", lambda e: self.configure(bg=self.color))
        self.bind("<ButtonPress-1>", lambda e: self.configure(bg=shade(self.color, 0.8)))
        self.bind("<ButtonRelease-1>", self.clicked)

    def clicked(self, event):
        self.configure(bg=shade(self.color, 1.12))
        inside = 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height()
        if inside:
            self.command()


class NavItem(tk.Frame):
    """One row of the sidebar."""

    def __init__(self, parent, icon, text, command):
        super().__init__(parent, bg=SIDEBAR, cursor="hand2")
        self.command = command
        self.active = False
        self.icon = tk.Label(self, text=icon, bg=SIDEBAR, fg=SIDEBAR_TEXT,
                             font=("Segoe UI", 12), width=2)
        self.icon.pack(side="left", padx=(14, 4), pady=11)
        self.label = tk.Label(self, text=text, bg=SIDEBAR, fg=SIDEBAR_TEXT,
                              font=("Segoe UI", 11, "bold"), anchor="w")
        self.label.pack(side="left", fill="x", expand=True)
        for widget in (self, self.icon, self.label):
            widget.bind("<Enter>", self.on_enter)
            widget.bind("<Leave>", self.on_leave)
            widget.bind("<Button-1>", lambda e: self.command())

    def paint(self, bg, fg):
        self.configure(bg=bg)
        self.icon.configure(bg=bg, fg=fg)
        self.label.configure(bg=bg, fg=fg)

    def set_active(self, active):
        self.active = active
        if active:
            self.paint(CARD, SIDEBAR)
        else:
            self.paint(SIDEBAR, SIDEBAR_TEXT)

    def on_enter(self, _event=None):
        if not self.active:
            self.paint(SIDEBAR_HOVER, "white")

    def on_leave(self, _event=None):
        if not self.active:
            self.paint(SIDEBAR, SIDEBAR_TEXT)


class Segmented(tk.Frame):
    """A small toggle, like  [ Today | All time ]."""

    def __init__(self, parent, options, command):
        super().__init__(parent, bg=SOFT)
        self.command = command
        self.current = options[0]
        self.buttons = {}
        for option in options:
            button = tk.Label(self, text=option, font=("Segoe UI", 9, "bold"),
                              padx=12, pady=5, cursor="hand2")
            button.pack(side="left", padx=2, pady=2)
            button.bind("<Button-1>", lambda e, o=option: self.select(o))
            self.buttons[option] = button
        self.paint()

    def select(self, option):
        self.current = option
        self.paint()
        self.command(option)

    def paint(self):
        for option, button in self.buttons.items():
            if option == self.current:
                button.configure(bg=CARD, fg=PRIMARY)
            else:
                button.configure(bg=SOFT, fg=MUTED)


# ----------------------------------------------------------------------
# The app
# ----------------------------------------------------------------------
class TrackerApp:
    def __init__(self, root):
        self.root = root
        self.products, skipped = load_products()

        # state used by the Status and Reports pages
        self.sales_cache = []
        self.chart_data = []
        self.best_rows = []
        self.best_mode = "Today"
        self.table_mode = "In stock"
        self.report_mode = "All products"
        self.stat = {}
        self.pages = {}

        root.title("Sari-Sari Store Tracker")
        root.geometry("1180x740")
        root.minsize(1000, 640)
        root.configure(bg=BG)

        self.today_text = date.today().strftime("%A, %B %d, %Y")
        hour = datetime.now().hour
        self.greeting = ("Magandang umaga!" if hour < 12 else
                         "Magandang hapon!" if hour < 18 else "Magandang gabi!")
        self.setup_styles()
        self.build_sidebar()

        self.content = tk.Frame(root, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)
        self.awning = tk.Canvas(self.content, height=26, bg=BG, highlightthickness=0)
        self.awning.pack(fill="x")
        self.awning.bind("<Configure>", self.draw_awning)
        self.build_transaction_page()
        self.build_status_page()
        self.build_reports_page()

        self.refresh()
        self.welcome()
        if skipped:
            self.write(f"\n\nNote: {skipped} bad line(s) in products.txt were skipped.",
                       "warn")
        self.show_page("Transaction")

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure("Treeview", background=CARD, fieldbackground=CARD,
                        foreground=INK, rowheight=32, borderwidth=0,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=BG, foreground=MUTED,
                        relief="flat", borderwidth=0, padding=(8, 8),
                        font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", SELECT)],
                  foreground=[("selected", INK)])
        style.map("Treeview.Heading", background=[("active", BG)])
        style.configure("Vertical.TScrollbar", background=SOFT, troughcolor=CARD,
                        bordercolor=CARD, arrowcolor=MUTED, relief="flat")
        style.configure("Dark.Vertical.TScrollbar", background="#3A3670",
                        troughcolor=INK, bordercolor=INK, arrowcolor="#B8B3F0",
                        relief="flat")

    # ------------------------------------------------------------------
    # Sidebar and page switching
    # ------------------------------------------------------------------
    def build_sidebar(self):
        side = tk.Frame(self.root, bg=SIDEBAR, width=210)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        logo = tk.Frame(side, bg=SIDEBAR)
        logo.pack(fill="x", padx=18, pady=(22, 18))
        mark = tk.Canvas(logo, width=46, height=46, bg=SIDEBAR, highlightthickness=0)
        mark.pack(side="left")
        self.draw_logo(mark)
        words = tk.Frame(logo, bg=SIDEBAR)
        words.pack(side="left", padx=(10, 0))
        tk.Label(words, text="Sari-Sari", bg=SIDEBAR, fg="white",
                 font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(words, text="STORE TRACKER", bg=SIDEBAR, fg="#A5B4FC",
                 font=("Segoe UI", 7, "bold")).pack(anchor="w")

        tk.Label(side, text="MENU", bg=SIDEBAR, fg="#A5B4FC", anchor="w",
                 font=("Segoe UI", 8, "bold")).pack(fill="x", padx=24, pady=(0, 6))

        self.nav = {}
        for icon, name in (("\U0001F6D2", "Transaction"), ("\U0001F4CA", "Status"),
                           ("\U0001F4CB", "Reports")):
            item = NavItem(side, icon, name, lambda n=name: self.show_page(n))
            item.pack(fill="x", padx=10, pady=2)
            self.nav[name] = item

        NavItem(side, "\u2715", "Exit", self.exit_app).pack(
            side="bottom", fill="x", padx=10, pady=(0, 20))

        # Slogan card (packed after Exit, so it sits just above it)
        card_bg = "#3A30B8"
        card = tk.Frame(side, bg=card_bg)
        card.pack(side="bottom", fill="x", padx=14, pady=(0, 14))
        tk.Label(card, text="\U0001F3EA", bg=card_bg,
                 font=("Segoe UI Emoji", 20)).pack(anchor="w", padx=14, pady=(12, 0))
        tk.Label(card, text="Track stock \u2022 Record sales \u2022 Grow",
                 bg=card_bg, fg="#A5B4FC", justify="left", wraplength=160,
                 font=("Segoe UI", 8)).pack(anchor="w", padx=14, pady=(0, 12))

    @staticmethod
    def draw_logo(canvas):
        """A tiny storefront: striped awning, window and door."""
        canvas.create_rectangle(7, 18, 39, 42, fill="white", width=0)   # shop body
        canvas.create_rectangle(11, 26, 19, 34, fill=SELECT, width=0)   # window
        canvas.create_rectangle(25, 26, 34, 42, fill=PRIMARY, width=0)  # door
        for i in range(4):                                              # awning
            x0 = 7 + i * 8
            color = "#FFD166" if i % 2 == 0 else "#FF7A90"
            canvas.create_rectangle(x0, 8, x0 + 8, 16, fill=color, width=0)
            canvas.create_arc(x0, 10, x0 + 8, 22, start=180, extent=180,
                              fill=color, width=0)

    def draw_awning(self, _event=None):
        """A striped shop awning across the top of the content area."""
        canvas = self.awning
        canvas.delete("all")
        width = canvas.winfo_width()
        stripe = 44
        for i in range(width // stripe + 2):
            x0 = i * stripe
            color = PRIMARY if i % 2 == 0 else "#FFD166"
            canvas.create_rectangle(x0, 0, x0 + stripe, 12, fill=color, width=0)
            canvas.create_arc(x0, 0, x0 + stripe, 24, start=180, extent=180,
                              fill=color, width=0)

    def show_page(self, name):
        for frame in self.pages.values():
            frame.pack_forget()
        self.pages[name].pack(fill="both", expand=True)
        for page_name, item in self.nav.items():
            item.set_active(page_name == name)
        if name == "Status":
            self.refresh_dashboard()
        elif name == "Reports":
            self.refresh_reports()

    def page_header(self, page, title, subtitle):
        """Title on the left. Returns an empty frame on the right for buttons."""
        head = tk.Frame(page, bg=BG)
        head.pack(fill="x", padx=26, pady=(22, 14))
        text = tk.Frame(head, bg=BG)
        text.pack(side="left")
        tk.Label(text, text=title, bg=BG, fg=INK,
                 font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(text, text=subtitle, bg=BG, fg=MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w")
        actions = tk.Frame(head, bg=BG)
        actions.pack(side="right")
        return actions

    def make_card(self, parent):
        return tk.Frame(parent, bg=CARD, highlightbackground=CARD_BORDER,
                        highlightcolor=CARD_BORDER, highlightthickness=1)

    def titled_card(self, parent, title, row, column, columnspan=1):
        """A white card placed in a grid, with a title row. Returns (card, head)."""
        card = self.make_card(parent)
        card.grid(row=row, column=column, columnspan=columnspan,
                  sticky="nsew", padx=6, pady=6)
        head = tk.Frame(card, bg=CARD)
        head.pack(fill="x", padx=18, pady=(14, 6))
        tk.Label(head, text=title, bg=CARD, fg=INK,
                 font=("Segoe UI", 12, "bold")).pack(side="left")
        return card, head

    def make_table(self, parent, height=5):
        wrap = tk.Frame(parent, bg=CARD)
        tree = ttk.Treeview(wrap, show="headings", selectmode="browse", height=height)
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        tree.tag_configure("low", foreground=WARN_DARK)
        return wrap, tree

    def fill_tree(self, tree, columns, rows):
        """columns: list of (name, width, anchor). rows: list of (values, tag)."""
        for row in tree.get_children():
            tree.delete(row)
        tree["columns"] = [c[0] for c in columns]
        for name, width, anchor in columns:
            tree.heading(name, text=name, anchor=anchor)
            tree.column(name, width=width, minwidth=60, anchor=anchor,
                        stretch=True)
        for values, tag in rows:
            tree.insert("", "end", values=values, tags=(tag,))

    # ------------------------------------------------------------------
    # PAGE 1: Transaction (the original screen)
    # ------------------------------------------------------------------
    def build_transaction_page(self):
        page = tk.Frame(self.content, bg=BG)
        self.pages["Transaction"] = page
        actions = self.page_header(page, "Transaction",
                                   f"{self.greeting}  \u2022  {self.today_text}")
        FlatButton(actions, "\uff0b  Add Product", PRIMARY, self.do_add).pack(side="left", padx=4)
        FlatButton(actions, "\U0001F6D2  Record Sale", PRIMARY, self.do_sale).pack(side="left", padx=4)
        FlatButton(actions, "\u21bb  Restock", PRIMARY, self.do_restock).pack(side="left", padx=4)

        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=26, pady=(0, 24))
        body.columnconfigure(0, weight=0, minsize=290)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # Product list card: available product names only (no amounts)
        list_box = self.make_card(body)
        list_box.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        top = tk.Frame(list_box, bg=CARD)
        top.pack(fill="x", padx=14, pady=(14, 4))
        tk.Label(top, text="Available products", bg=CARD, fg=INK,
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        self.count_label = tk.Label(top, text="", bg=CARD, fg=PRIMARY,
                                    font=("Segoe UI", 9, "bold"))
        self.count_label.pack(side="right")
        tk.Label(list_box, text="Click for details \u2022 double-click to sell",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 8),
                 anchor="w").pack(fill="x", padx=14)

        # Search box: filters the list as you type
        self.search_var = tk.StringVar()
        search = tk.Frame(list_box, bg=FIELD, highlightthickness=1,
                          highlightbackground=CARD_BORDER, highlightcolor=PRIMARY)
        search.pack(fill="x", padx=14, pady=(10, 4))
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
        inner.pack(fill="both", expand=True, padx=8, pady=(6, 10))
        self.listbox = tk.Listbox(inner, bg=CARD, fg=INK, bd=0,
                                  highlightthickness=0, font=("Segoe UI", 12),
                                  activestyle="none", selectbackground=SELECT,
                                  selectforeground=INK, exportselection=False)
        scroll = ttk.Scrollbar(inner, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        self.listbox.bind("<Double-Button-1>", lambda e: self.do_sale())
        self.search_var.trace_add("write", lambda *args: self.refresh())

        # Dark terminal card: messages, details, results
        term_box = tk.Frame(body, bg=INK, highlightbackground=INK,
                            highlightcolor=INK, highlightthickness=2)
        term_box.grid(row=0, column=1, sticky="nsew")
        self.terminal = tk.Text(term_box, bg=INK, fg=TERM_TEXT, bd=0,
                                highlightthickness=0, wrap="word",
                                font=("Consolas", 11), padx=22, pady=18,
                                state="disabled", spacing1=2, spacing3=2)
        scroll2 = ttk.Scrollbar(term_box, orient="vertical",
                                style="Dark.Vertical.TScrollbar",
                                command=self.terminal.yview)
        self.terminal.configure(yscrollcommand=scroll2.set)
        scroll2.pack(side="right", fill="y")
        self.terminal.pack(side="left", fill="both", expand=True)

        self.terminal.tag_configure("title", foreground=TERM_TITLE,
                                    font=("Segoe UI", 15, "bold"))
        self.terminal.tag_configure("good", foreground=GOOD, font=("Segoe UI", 15, "bold"))
        self.terminal.tag_configure("bad", foreground=BAD, font=("Segoe UI", 15, "bold"))
        self.terminal.tag_configure("warn", foreground=WARN)
        self.terminal.tag_configure("slogan", foreground=TERM_TITLE,
                                    font=("Segoe UI", 12, "italic"))
        self.terminal.tag_configure("muted", foreground="#B8BCCB")

    # ------------------------------------------------------------------
    # PAGE 2: Status (dashboard)
    # ------------------------------------------------------------------
    def build_status_page(self):
        page = tk.Frame(self.content, bg=BG)
        self.pages["Status"] = page
        actions = self.page_header(page, "Status", "Dashboard \u2022 " + self.today_text)
        FlatButton(actions, "\u21bb  Refresh", PRIMARY,
                   self.refresh_dashboard).pack(side="left")

        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        for column in range(4):
            body.columnconfigure(column, weight=1, uniform="cols")
        body.rowconfigure(1, weight=1)
        body.rowconfigure(2, weight=1)

        # Row 0: four number cards
        self.stat_card(body, 0, "sales", "TODAY'S SALES", PRIMARY)
        self.stat_card(body, 1, "items", "ITEMS SOLD TODAY", GOOD)
        self.stat_card(body, 2, "available", "AVAILABLE PRODUCTS", "#4FC3F7")
        self.stat_card(body, 3, "low", "LOW STOCK", WARN)

        # Row 1: daily sales chart + best sellers
        chart_card, head = self.titled_card(body, "Daily sales report", 1, 0, 2)
        tk.Label(head, text="Last 7 days", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="right")
        self.chart_canvas = tk.Canvas(chart_card, bg=CARD, highlightthickness=0,
                                      height=150)
        self.chart_canvas.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.chart_canvas.bind("<Configure>", lambda e: self.draw_chart())

        best_card, head = self.titled_card(body, "Best-selling products", 1, 2, 2)
        Segmented(head, ["Today", "All time"], self.set_best_mode).pack(side="right")
        self.best_canvas = tk.Canvas(best_card, bg=CARD, highlightthickness=0,
                                     height=150)
        self.best_canvas.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        self.best_canvas.bind("<Configure>", lambda e: self.draw_best())

        # Row 2: available products table
        table_card, head = self.titled_card(body, "Available products", 2, 0, 4)
        Segmented(head, ["In stock", "Sold today"],
                  self.set_table_mode).pack(side="right")
        wrap, self.dash_tree = self.make_table(table_card, height=5)
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 12))

    def stat_card(self, parent, column, key, title, tint):
        card = self.make_card(parent)
        card.grid(row=0, column=column, sticky="nsew", padx=6, pady=(0, 6))
        tk.Frame(card, bg=tint, width=5).pack(side="left", fill="y")
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="both", expand=True, padx=16, pady=12)
        tk.Label(inner, text=title, bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        value = tk.Label(inner, text="", bg=CARD, fg=INK,
                         font=("Segoe UI", 20, "bold"))
        value.pack(anchor="w")
        sub = tk.Label(inner, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9))
        sub.pack(anchor="w")
        self.stat[key] = (value, sub)

    def set_best_mode(self, mode):
        self.best_mode = mode
        self.compute_best()
        self.draw_best()

    def set_table_mode(self, mode):
        self.table_mode = mode
        self.fill_dashboard_table()

    def sales_today_by_product(self):
        """{product: (quantity sold today, money today)}"""
        today = str(date.today())
        totals = {}
        for sale in self.sales_cache:
            if sale["date"] == today:
                qty, money = totals.get(sale["name"], (0, 0.0))
                totals[sale["name"]] = (qty + sale["qty"], money + sale["total"])
        return totals

    def compute_best(self):
        today = str(date.today())
        totals = {}
        for sale in self.sales_cache:
            if self.best_mode == "Today" and sale["date"] != today:
                continue
            totals[sale["name"]] = totals.get(sale["name"], 0) + sale["qty"]
        self.best_rows = sorted(totals.items(), key=lambda pair: pair[1],
                                reverse=True)[:5]

    def refresh_dashboard(self):
        self.sales_cache, _skipped = load_sales()
        today = str(date.today())
        count, total, best, best_qty = daily_summary(self.sales_cache, today)
        items_sold = sum(s["qty"] for s in self.sales_cache if s["date"] == today)
        available = [n for n, i in self.products.items() if i["stock"] > 0]
        low = low_stock_items(self.products)

        sales_value, sales_sub = self.stat["sales"]
        sales_value.configure(text=f"{PESO}{total:,.2f}")
        sales_sub.configure(text=f"{count} sale{'s' if count != 1 else ''} today")

        items_value, items_sub = self.stat["items"]
        items_value.configure(text=str(items_sold))
        items_sub.configure(text=f"Best: {best}" if best else "No sales yet")

        avail_value, avail_sub = self.stat["available"]
        avail_value.configure(text=str(len(available)))
        avail_sub.configure(text=f"of {len(self.products)} products")

        low_value, low_sub = self.stat["low"]
        low_value.configure(text=str(len(low)),
                            fg=WARN_DARK if low else INK)
        low_sub.configure(text=f"{LOW_STOCK_LIMIT} or fewer left")

        # last 7 days for the chart
        self.chart_data = []
        for days_ago in range(6, -1, -1):
            day = date.today() - timedelta(days=days_ago)
            money = sum(s["total"] for s in self.sales_cache if s["date"] == str(day))
            self.chart_data.append((day.strftime("%a"), money, days_ago == 0))

        self.compute_best()
        self.fill_dashboard_table()
        self.draw_chart()
        self.draw_best()

    def fill_dashboard_table(self):
        if self.table_mode == "In stock":
            columns = (("Product", 240, "w"), ("Price", 110, "e"),
                       ("Stock", 90, "e"), ("Status", 120, "center"))
            rows = []
            for name, item in self.products.items():
                if item["stock"] > 0:
                    is_low = item["stock"] <= LOW_STOCK_LIMIT
                    rows.append(((name, f"{PESO}{item['price']:,.2f}", item["stock"],
                                  "Low stock" if is_low else "In stock"),
                                 "low" if is_low else "ok"))
        else:
            columns = (("Product", 240, "w"), ("Qty sold", 110, "e"),
                       ("Sales", 110, "e"), ("Left in stock", 120, "e"))
            rows = []
            sold = self.sales_today_by_product()
            for name, (qty, money) in sorted(sold.items(), key=lambda p: p[1][0],
                                             reverse=True):
                left = self.products[name]["stock"] if name in self.products else "-"
                rows.append(((name, qty, f"{PESO}{money:,.2f}", left), "ok"))
        self.fill_tree(self.dash_tree, columns, rows)

    @staticmethod
    def nice_ceiling(value):
        """Round up to a tidy chart maximum (1, 2 or 5 times a power of 10)."""
        if value <= 0:
            return 100
        magnitude = 10 ** (len(str(int(value))) - 1)
        for step in (1, 2, 5, 10):
            if value <= step * magnitude:
                return step * magnitude

    def draw_chart(self):
        canvas = self.chart_canvas
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 80 or height < 80 or not self.chart_data:
            return
        left, right, top, bottom = 56, 14, 22, 28
        plot_w, plot_h = width - left - right, height - top - bottom
        top_value = self.nice_ceiling(max(v for _, v, _ in self.chart_data))
        base = top + plot_h

        for fraction in (0, 0.5, 1):
            y = base - plot_h * fraction
            canvas.create_line(left, y, width - right, y, fill=CARD_BORDER)
            canvas.create_text(left - 8, y, anchor="e", fill=MUTED,
                               text=f"{PESO}{top_value * fraction:,.0f}",
                               font=("Segoe UI", 8))

        slot = plot_w / len(self.chart_data)
        bar_width = min(46, slot * 0.5)
        for index, (label, value, is_today) in enumerate(self.chart_data):
            center = left + slot * index + slot / 2
            bar_height = plot_h * value / top_value
            if value > 0:
                canvas.create_rectangle(center - bar_width / 2, base - bar_height,
                                        center + bar_width / 2, base, width=0,
                                        fill=PRIMARY if is_today else PRIMARY_SOFT)
                canvas.create_text(center, base - bar_height - 5, anchor="s",
                                   text=f"{value:,.0f}", fill=INK,
                                   font=("Segoe UI", 8, "bold"))
            canvas.create_text(center, base + 8, anchor="n", text=label,
                               fill=INK if is_today else MUTED,
                               font=("Segoe UI", 9, "bold" if is_today else "normal"))

    def draw_best(self):
        canvas = self.best_canvas
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 80 or height < 60:
            return
        if not self.best_rows:
            canvas.create_text(width / 2, height / 2, text="No sales yet",
                               fill=MUTED, font=("Segoe UI", 10))
            return
        peak = self.best_rows[0][1]
        row_height = max(30, min(40, (height - 8) / 5))
        for index, (name, qty) in enumerate(self.best_rows):
            y = 6 + index * row_height
            canvas.create_text(4, y, anchor="nw", text=name, fill=INK,
                               font=("Segoe UI", 10, "bold"))
            canvas.create_text(width - 4, y, anchor="ne", text=f"{qty} sold",
                               fill=MUTED, font=("Segoe UI", 9))
            canvas.create_rectangle(4, y + 20, width - 4, y + 27, fill=SOFT, width=0)
            canvas.create_rectangle(4, y + 20, 4 + (width - 8) * qty / peak, y + 27,
                                    fill=PRIMARY, width=0)

    # ------------------------------------------------------------------
    # PAGE 3: Reports
    # ------------------------------------------------------------------
    def build_reports_page(self):
        page = tk.Frame(self.content, bg=BG)
        self.pages["Reports"] = page
        self.page_header(page, "Reports", self.today_text)

        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=26, pady=(0, 24))
        Segmented(body, ["All products", "Low-stock alerts", "Daily sales"],
                  self.set_report_mode).pack(anchor="w", pady=(0, 12))

        card = self.make_card(body)
        card.pack(fill="both", expand=True)
        self.report_summary = tk.Label(card, text="", bg=CARD, fg=INK, anchor="w",
                                       font=("Segoe UI", 11, "bold"))
        self.report_summary.pack(fill="x", padx=18, pady=(16, 8))
        wrap, self.report_tree = self.make_table(card, height=12)
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    def set_report_mode(self, mode):
        self.report_mode = mode
        self.refresh_reports()

    def refresh_reports(self):
        mode = self.report_mode
        if mode == "All products":
            columns = (("Product", 260, "w"), ("Price", 120, "e"),
                       ("Stock", 100, "e"), ("Value", 140, "e"))
            rows = [((name, f"{PESO}{item['price']:,.2f}", item["stock"],
                      f"{PESO}{item['price'] * item['stock']:,.2f}"),
                     "low" if item["stock"] <= LOW_STOCK_LIMIT else "ok")
                    for name, item in self.products.items()]
            summary = (f"{len(self.products)} products \u2022 Total inventory value: "
                       f"{PESO}{inventory_value(self.products):,.2f}")
            if not self.products:
                summary = "No products yet. Add your first one in Transaction."
        elif mode == "Low-stock alerts":
            columns = (("Product", 260, "w"), ("Stock left", 120, "e"),
                       ("Price", 120, "e"))
            low = low_stock_items(self.products)
            rows = [((name, stock, f"{PESO}{self.products[name]['price']:,.2f}"), "low")
                    for name, stock in low]
            summary = (f"Items with {LOW_STOCK_LIMIT} or less in stock"
                       if low else "No low-stock items. Nice!")
        else:
            columns = (("Product", 260, "w"), ("Qty sold", 120, "e"),
                       ("Total", 140, "e"))
            sales, skipped = load_sales()
            self.sales_cache = sales
            today = str(date.today())
            count, total, best, best_qty = daily_summary(sales, today)
            sold = self.sales_today_by_product()
            rows = [((name, qty, f"{PESO}{money:,.2f}"), "ok")
                    for name, (qty, money) in sorted(sold.items(),
                                                     key=lambda p: p[1][0],
                                                     reverse=True)]
            if count == 0:
                summary = f"{today} \u2022 No sales recorded today."
            else:
                summary = (f"{today} \u2022 {count} sale{'s' if count != 1 else ''} "
                           f"\u2022 {PESO}{total:,.2f} \u2022 "
                           f"Best-selling: {best} ({best_qty} sold)")
            if skipped:
                summary += f"  (Note: {skipped} bad line(s) in sales.txt skipped)"
        self.report_summary.configure(text=summary)
        self.fill_tree(self.report_tree, columns, rows)

    # ------------------------------------------------------------------
    # Transaction page helpers
    # ------------------------------------------------------------------
    def show(self, title, body="", tone="title"):
        """Replace everything in the dark terminal box."""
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
                  "Use the buttons on top to add, sell or restock.\n"
                  "Open Status for the dashboard and Reports for the tables.")
        self.write("\n\n\u2726  ", "slogan")

    def refresh(self):
        """Redraw the product list (available items only, filtered by search)."""
        query = self.search_var.get().strip().lower()
        self.listbox.delete(0, "end")
        for name, item in self.products.items():
            if item["stock"] > 0 and query in name.lower():
                self.listbox.insert("end", name)
        label = "found" if query else "in stock"
        self.count_label.configure(text=f"{self.listbox.size()} {label}")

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

    # ------------------------------------------------------------------
    # Pop-up form (one window for all the fields)
    # ------------------------------------------------------------------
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

        # center over the main window
        win.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - win.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - win.winfo_height()) // 2
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")

        # focus the first empty box (the quantity box when the product is filled in)
        for key, label, kind, initial in fields:
            if initial == "":
                entries[key][0].focus_set()
                break
        else:
            entries[fields[0][0]][0].focus_set()
        win.grab_set()
        self.root.wait_window(win)
        return result or None

    # ------------------------------------------------------------------
    # Transactions
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Exit
    # ------------------------------------------------------------------
    def exit_app(self):
        # Every change is already saved right after it happens.
        self.root.destroy()


def main():
    root = tk.Tk()
    TrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
