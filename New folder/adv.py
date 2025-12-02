# event_manager.py
"""
Event Management System (CustomTkinter + SQLite)
Features:
- Tables: Clients, Packages, Events, Payments
- Events restricted to event_type in {Birthday, Wedding, Binyag}
- Packages (bundles) are per event type with their own prices
- CRUD for Clients, Packages, Events, Payments
- Simple Analytics view (counts and revenue)
"""

import os
import sqlite3
from datetime import datetime
import customtkinter as ctk
from tkinter import messagebox
from tkinter import ttk

DB_PATH = os.path.join(os.path.dirname(__file__), "events.db")

# --- Database helpers -------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # Clients
    cur.execute("""
    CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        notes TEXT
    );
    """)
    # Packages (bundles)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS packages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type TEXT NOT NULL CHECK(event_type IN ('Birthday','Wedding','Binyag')),
        name TEXT NOT NULL,
        price INTEGER NOT NULL
    );
    """)
    # Events
    cur.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER NOT NULL,
        event_type TEXT NOT NULL CHECK(event_type IN ('Birthday','Wedding','Binyag')),
        package_id INTEGER NOT NULL,
        event_date TEXT NOT NULL,
        venue_notes TEXT,
        FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE,
        FOREIGN KEY(package_id) REFERENCES packages(id) ON DELETE RESTRICT
    );
    """)
    # Payments
    cur.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL,
        amount INTEGER NOT NULL,
        payment_date TEXT NOT NULL,
        method TEXT,
        notes TEXT,
        FOREIGN KEY(event_id) REFERENCES events(id) ON DELETE CASCADE
    );
    """)
    conn.commit()

    # Prepopulate packages if empty
    cur.execute("SELECT COUNT(*) as c FROM packages")
    if cur.fetchone()["c"] == 0:
        packages = [
            # Birthday
            ("Birthday", "Basic Birthday", 5000),
            ("Birthday", "Standard Birthday", 8000),
            ("Birthday", "Premium Birthday", 12000),
            # Wedding
            ("Wedding", "Simple Wedding", 15000),
            ("Wedding", "Elegant Wedding", 25000),
            ("Wedding", "Grand Wedding", 40000),
            # Binyag
            ("Binyag", "Basic Binyag", 4000),
            ("Binyag", "Family Binyag", 7000),
            ("Binyag", "Premium Binyag", 10000),
        ]
        cur.executemany("INSERT INTO packages (event_type, name, price) VALUES (?, ?, ?)", packages)
        conn.commit()

    conn.close()

# --- Application GUI -------------------------------------------------------
ctk.set_appearance_mode("System")  # "System", "Dark", "Light"
ctk.set_default_color_theme("blue")

class EventManagerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Event Management System")
        self.geometry("1000x640")
        self.minsize(900, 600)

        # Sidebar/navigation
        self.sidebar = ctk.CTkFrame(self, width=220)
        self.sidebar.pack(side="left", fill="y")

        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(side="right", fill="both", expand=True)

        self.nav_buttons = {}
        pages = [("Clients", self.show_clients),
                 ("Packages", self.show_packages),
                 ("Events", self.show_events),
                 ("Payments", self.show_payments),
                 ("Analytics", self.show_analytics)]
        for i, (label, cmd) in enumerate(pages):
            btn = ctk.CTkButton(master=self.sidebar, text=label, command=cmd, width=200)
            btn.pack(pady=(20 if i == 0 else 10, 0))
            self.nav_buttons[label] = btn

        # top-label
        self.header = ctk.CTkLabel(self.sidebar, text="Event System", font=ctk.CTkFont(size=16, weight="bold"))
        self.header.pack(side="bottom", pady=12)

        # Container for page content
        self.page_container = ctk.CTkFrame(self.main_frame)
        self.page_container.pack(fill="both", expand=True, padx=12, pady=12)

        # Keep references to page frames
        self.pages = {}
        self.create_pages()
        self.show_clients()  # default

    def create_pages(self):
        self.pages["Clients"] = ClientsPage(self.page_container, self)
        self.pages["Packages"] = PackagesPage(self.page_container, self)
        self.pages["Events"] = EventsPage(self.page_container, self)
        self.pages["Payments"] = PaymentsPage(self.page_container, self)
        self.pages["Analytics"] = AnalyticsPage(self.page_container, self)

    def switch_page(self, page_name):
        for frame in self.page_container.winfo_children():
            frame.pack_forget()
        page = self.pages.get(page_name)
        if page:
            page.pack(fill="both", expand=True)
            page.refresh()

    def show_clients(self): self.switch_page("Clients")
    def show_packages(self): self.switch_page("Packages")
    def show_events(self): self.switch_page("Events")
    def show_payments(self): self.switch_page("Payments")
    def show_analytics(self): self.switch_page("Analytics")

# --- Base Page ----------------------------------------------------------------
class BasePage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app

    def refresh(self):
        pass

# --- Clients Page -------------------------------------------------------------
class ClientsPage(BasePage):
    def __init__(self, master, app):
        super().__init__(master, app)
        header = ctk.CTkLabel(self, text="Clients", font=ctk.CTkFont(size=18, weight="bold"))
        header.pack(pady=8)

        # Treeview for list of clients
        cols = ("id", "name", "phone", "email", "notes")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for c in cols:
            self.tree.heading(c, text=c.title())
            self.tree.column(c, anchor="w", width=140 if c=="notes" else 120)
        self.tree.pack(fill="both", expand=True, padx=12, pady=6)

        # Buttons
        btns = ctk.CTkFrame(self)
        btns.pack(pady=6)
        ctk.CTkButton(btns, text="Add", command=self.add_client).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text="Edit", command=self.edit_client).grid(row=0, column=1, padx=6)
        ctk.CTkButton(btns, text="Delete", command=self.delete_client).grid(row=0, column=2, padx=6)
        ctk.CTkButton(btns, text="Refresh", command=self.refresh).grid(row=0, column=3, padx=6)

        self.refresh()

    def refresh(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        conn = get_conn()
        cur = conn.cursor()
        for row in cur.execute("SELECT * FROM clients ORDER BY id DESC"):
            self.tree.insert("", "end", values=(row["id"], row["name"], row["phone"] or "", row["email"] or "", row["notes"] or ""))
        conn.close()

    def add_client(self):
        ClientForm(self, "Add Client", None, on_save=lambda: self.refresh())

    def edit_client(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select a client to edit.")
            return
        values = self.tree.item(sel[0])["values"]
        client_id = values[0]
        ClientForm(self, "Edit Client", client_id, on_save=lambda: self.refresh())

    def delete_client(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select a client to delete.")
            return
        values = self.tree.item(sel[0])["values"]
        client_id, name = values[0], values[1]
        if messagebox.askyesno("Confirm Delete", f"Delete client '{name}'? This will also delete their events/payments."):
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("DELETE FROM clients WHERE id = ?", (client_id,))
            conn.commit()
            conn.close()
            self.refresh()

class ClientForm(ctk.CTkToplevel):
    def __init__(self, parent, title, client_id=None, on_save=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("420x340")
        self.client_id = client_id
        self.on_save = on_save

        self.name_var = ctk.StringVar()
        self.phone_var = ctk.StringVar()
        self.email_var = ctk.StringVar()
        self.notes_var = ctk.StringVar()

        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(pady=6)
        frm = ctk.CTkFrame(self)
        frm.pack(padx=12, pady=8, fill="both", expand=True)

        ctk.CTkLabel(frm, text="Name").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.name_var).pack(fill="x", pady=2)
        ctk.CTkLabel(frm, text="Phone").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.phone_var).pack(fill="x", pady=2)
        ctk.CTkLabel(frm, text="Email").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.email_var).pack(fill="x", pady=2)
        ctk.CTkLabel(frm, text="Notes").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.notes_var).pack(fill="x", pady=2)

        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Save", command=self.save).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy).pack(side="left", padx=6)

        if client_id:
            self.load_client()

    def load_client(self):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM clients WHERE id=?", (self.client_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            self.name_var.set(row["name"])
            self.phone_var.set(row["phone"] or "")
            self.email_var.set(row["email"] or "")
            self.notes_var.set(row["notes"] or "")

    def save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("Validation", "Name is required.")
            return
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        notes = self.notes_var.get().strip()
        conn = get_conn()
        cur = conn.cursor()
        if self.client_id:
            cur.execute("UPDATE clients SET name=?, phone=?, email=?, notes=? WHERE id=?",
                        (name, phone, email, notes, self.client_id))
        else:
            cur.execute("INSERT INTO clients (name, phone, email, notes) VALUES (?, ?, ?, ?)",
                        (name, phone, email, notes))
        conn.commit()
        conn.close()
        if self.on_save:
            self.on_save()
        self.destroy()

# --- Packages Page -----------------------------------------------------------
class PackagesPage(BasePage):
    def __init__(self, master, app):
        super().__init__(master, app)
        header = ctk.CTkLabel(self, text="Packages (Bundles)", font=ctk.CTkFont(size=18, weight="bold"))
        header.pack(pady=8)

        cols = ("id", "event_type", "name", "price")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for c in cols:
            self.tree.heading(c, text=c.title())
            self.tree.column(c, anchor="w", width=150)
        self.tree.pack(fill="both", expand=True, padx=12, pady=6)

        btns = ctk.CTkFrame(self)
        btns.pack(pady=6)
        ctk.CTkButton(btns, text="Add", command=self.add_package).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text="Edit", command=self.edit_package).grid(row=0, column=1, padx=6)
        ctk.CTkButton(btns, text="Delete", command=self.delete_package).grid(row=0, column=2, padx=6)
        ctk.CTkButton(btns, text="Refresh", command=self.refresh).grid(row=0, column=3, padx=6)

        self.refresh()

    def refresh(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        conn = get_conn()
        cur = conn.cursor()
        for row in cur.execute("SELECT * FROM packages ORDER BY event_type, price"):
            self.tree.insert("", "end", values=(row["id"], row["event_type"], row["name"], row["price"]))
        conn.close()

    def add_package(self):
        PackageForm(self, "Add Package", None, on_save=self.refresh)

    def edit_package(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select a package to edit.")
            return
        pkg_id = self.tree.item(sel[0])["values"][0]
        PackageForm(self, "Edit Package", pkg_id, on_save=self.refresh)

    def delete_package(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select a package to delete.")
            return
        pkg_id, event_type, name = self.tree.item(sel[0])["values"][0:3]
        if messagebox.askyesno("Confirm Delete", f"Delete package '{name}' ({event_type})?"):
            conn = get_conn()
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM packages WHERE id = ?", (pkg_id,))
                conn.commit()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Cannot delete package because it's used by an event.")
            conn.close()
            self.refresh()

class PackageForm(ctk.CTkToplevel):
    def __init__(self, parent, title, pkg_id=None, on_save=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("420x300")
        self.pkg_id = pkg_id
        self.on_save = on_save

        self.event_type_var = ctk.StringVar(value="Birthday")
        self.name_var = ctk.StringVar()
        self.price_var = ctk.IntVar(value=0)

        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(pady=6)
        frm = ctk.CTkFrame(self)
        frm.pack(padx=12, pady=8, fill="both", expand=True)

        ctk.CTkLabel(frm, text="Event Type").pack(anchor="w", pady=(6,0))
        ctk.CTkOptionMenu(frm, values=["Birthday", "Wedding", "Binyag"], variable=self.event_type_var).pack(fill="x", pady=4)
        ctk.CTkLabel(frm, text="Package Name").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.name_var).pack(fill="x", pady=4)
        ctk.CTkLabel(frm, text="Price (PHP)").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.price_var).pack(fill="x", pady=4)

        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Save", command=self.save).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy).pack(side="left", padx=6)

        if self.pkg_id:
            self.load_package()

    def load_package(self):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM packages WHERE id=?", (self.pkg_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            self.event_type_var.set(row["event_type"])
            self.name_var.set(row["name"])
            self.price_var.set(row["price"])

    def save(self):
        name = self.name_var.get().strip()
        ev_type = self.event_type_var.get()
        try:
            price = int(self.price_var.get())
        except Exception:
            messagebox.showwarning("Validation", "Price must be a number.")
            return
        if not name:
            messagebox.showwarning("Validation", "Package name is required.")
            return
        conn = get_conn()
        cur = conn.cursor()
        if self.pkg_id:
            cur.execute("UPDATE packages SET event_type=?, name=?, price=? WHERE id=?",
                        (ev_type, name, price, self.pkg_id))
        else:
            cur.execute("INSERT INTO packages (event_type, name, price) VALUES (?, ?, ?)",
                        (ev_type, name, price))
        conn.commit()
        conn.close()
        if self.on_save:
            self.on_save()
        self.destroy()

# --- Events Page -------------------------------------------------------------
class EventsPage(BasePage):
    def __init__(self, master, app):
        super().__init__(master, app)
        header = ctk.CTkLabel(self, text="Events", font=ctk.CTkFont(size=18, weight="bold"))
        header.pack(pady=8)

        cols = ("id", "client", "event_type", "package", "event_date")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for c in cols:
            self.tree.heading(c, text=c.title())
            self.tree.column(c, anchor="w", width=160)
        self.tree.pack(fill="both", expand=True, padx=12, pady=6)

        btns = ctk.CTkFrame(self)
        btns.pack(pady=6)
        ctk.CTkButton(btns, text="Add", command=self.add_event).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text="Edit", command=self.edit_event).grid(row=0, column=1, padx=6)
        ctk.CTkButton(btns, text="Delete", command=self.delete_event).grid(row=0, column=2, padx=6)
        ctk.CTkButton(btns, text="Refresh", command=self.refresh).grid(row=0, column=3, padx=6)

        self.refresh()

    def refresh(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        conn = get_conn()
        cur = conn.cursor()
        query = """
        SELECT e.id, c.name as client, e.event_type, p.name as package, e.event_date
        FROM events e
        JOIN clients c ON e.client_id = c.id
        JOIN packages p ON e.package_id = p.id
        ORDER BY e.event_date DESC
        """
        for row in cur.execute(query):
            self.tree.insert("", "end", values=(row["id"], row["client"], row["event_type"], row["package"], row["event_date"]))
        conn.close()

    def add_event(self):
        EventForm(self, "Add Event", None, on_save=self.refresh)

    def edit_event(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select an event to edit.")
            return
        ev_id = self.tree.item(sel[0])["values"][0]
        EventForm(self, "Edit Event", ev_id, on_save=self.refresh)

    def delete_event(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select an event to delete.")
            return
        ev_id = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirm Delete", "Delete selected event?"):
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("DELETE FROM events WHERE id=?", (ev_id,))
            conn.commit()
            conn.close()
            self.refresh()

class EventForm(ctk.CTkToplevel):
    def __init__(self, parent, title, event_id=None, on_save=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("520x420")
        self.event_id = event_id
        self.on_save = on_save

        self.client_var = ctk.StringVar()
        self.event_type_var = ctk.StringVar(value="Birthday")
        self.package_var = ctk.IntVar()
        self.event_date_var = ctk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))
        self.venue_notes_var = ctk.StringVar()

        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(pady=6)
        frm = ctk.CTkFrame(self)
        frm.pack(padx=12, pady=8, fill="both", expand=True)

        # Client dropdown
        ctk.CTkLabel(frm, text="Client").pack(anchor="w", pady=(6,0))
        self.client_cb = ttk.Combobox(frm, state="readonly")
        self.client_cb.pack(fill="x", pady=4)

        # Event type
        ctk.CTkLabel(frm, text="Event Type").pack(anchor="w", pady=(6,0))
        types_menu = ctk.CTkOptionMenu(frm, values=["Birthday", "Wedding", "Binyag"], variable=self.event_type_var, command=self.on_event_type_changed)
        types_menu.pack(fill="x", pady=4)

        # Package dropdown (changes with event type)
        ctk.CTkLabel(frm, text="Package / Bundle").pack(anchor="w", pady=(6,0))
        self.package_cb = ttk.Combobox(frm, state="readonly")
        self.package_cb.pack(fill="x", pady=4)

        # Date
        ctk.CTkLabel(frm, text="Event Date (YYYY-MM-DD)").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.event_date_var).pack(fill="x", pady=4)

        ctk.CTkLabel(frm, text="Venue Notes (optional)").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.venue_notes_var).pack(fill="x", pady=4)

        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=12)
        ctk.CTkButton(btn_frame, text="Save", command=self.save).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy).pack(side="left", padx=6)

        self.load_clients()
        self.on_event_type_changed(self.event_type_var.get())

        if self.event_id:
            self.load_event()

    def load_clients(self):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM clients ORDER BY name")
        rows = cur.fetchall()
        conn.close()
        self.client_map = {f"{r['name']} (#{r['id']})": r['id'] for r in rows}
        names = list(self.client_map.keys())
        self.client_cb['values'] = names
        if names:
            self.client_cb.current(0)

    def on_event_type_changed(self, value):
        ev_type = value
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, name, price FROM packages WHERE event_type = ? ORDER BY price", (ev_type,))
        rows = cur.fetchall()
        conn.close()
        self.pkg_list = []
        display = []
        for r in rows:
            display.append(f"{r['name']} — ₱{r['price']} (#{r['id']})")
            self.pkg_list.append((r['id'], r['name'], r['price']))
        self.package_map = {display[i]: self.pkg_list[i][0] for i in range(len(display))}
        self.package_cb['values'] = display
        if display:
            self.package_cb.current(0)

    def load_event(self):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM events WHERE id=?", (self.event_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            messagebox.showerror("Not Found", "Event not found.")
            self.destroy()
            return
        # select client in combobox
        client_id = row["client_id"]
        # ensure clients loaded
        self.load_clients()
        found = None
        for k, v in self.client_map.items():
            if v == client_id:
                found = k
                break
        if found:
            try:
                idx = list(self.client_map.keys()).index(found)
                self.client_cb.current(idx)
            except Exception:
                pass
        # event type
        self.event_type_var.set(row["event_type"])
        self.on_event_type_changed(row["event_type"])
        # package
        pkg_id = row["package_id"]
        # find matching package display index
        found_pkg_idx = None
        for i, (pid, name, price) in enumerate(self.pkg_list):
            if pid == pkg_id:
                found_pkg_idx = i
                break
        if found_pkg_idx is not None:
            try:
                self.package_cb.current(found_pkg_idx)
            except Exception:
                pass
        # date & venue notes
        self.event_date_var.set(row["event_date"])
        self.venue_notes_var.set(row["venue_notes"] or "")
        conn.close()

    def save(self):
        # validation
        client_sel = self.client_cb.get()
        if not client_sel:
            messagebox.showwarning("Validation", "Select a client first.")
            return
        client_id = self.client_map.get(client_sel)
        event_type = self.event_type_var.get()
        pkg_display = self.package_cb.get()
        if not pkg_display:
            messagebox.showwarning("Validation", "Select a package for this event type.")
            return
        package_id = self.package_map.get(pkg_display)
        event_date = self.event_date_var.get().strip()
        try:
            # basic date validation: expect YYYY-MM-DD
            datetime.strptime(event_date, "%Y-%m-%d")
        except Exception:
            messagebox.showwarning("Validation", "Event date must be YYYY-MM-DD.")
            return
        venue_notes = self.venue_notes_var.get().strip()
        conn = get_conn()
        cur = conn.cursor()
        if self.event_id:
            cur.execute("""UPDATE events SET client_id=?, event_type=?, package_id=?, event_date=?, venue_notes=? WHERE id=?""",
                        (client_id, event_type, package_id, event_date, venue_notes, self.event_id))
        else:
            cur.execute("""INSERT INTO events (client_id, event_type, package_id, event_date, venue_notes)
                           VALUES (?, ?, ?, ?, ?)""",
                        (client_id, event_type, package_id, event_date, venue_notes))
        conn.commit()
        conn.close()
        if self.on_save:
            self.on_save()
        self.destroy()

# --- Payments Page -----------------------------------------------------------
class PaymentsPage(BasePage):
    def __init__(self, master, app):
        super().__init__(master, app)
        header = ctk.CTkLabel(self, text="Payments", font=ctk.CTkFont(size=18, weight="bold"))
        header.pack(pady=8)

        cols = ("id", "event", "client", "amount", "payment_date", "method")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        widths = {"id":60, "event":180, "client":160, "amount":100, "payment_date":120, "method":100}
        for c in cols:
            self.tree.heading(c, text=c.title())
            self.tree.column(c, anchor="w", width=widths.get(c, 100))
        self.tree.pack(fill="both", expand=True, padx=12, pady=6)

        btns = ctk.CTkFrame(self)
        btns.pack(pady=6)
        ctk.CTkButton(btns, text="Add", command=self.add_payment).grid(row=0, column=0, padx=6)
        ctk.CTkButton(btns, text="Edit", command=self.edit_payment).grid(row=0, column=1, padx=6)
        ctk.CTkButton(btns, text="Delete", command=self.delete_payment).grid(row=0, column=2, padx=6)
        ctk.CTkButton(btns, text="Refresh", command=self.refresh).grid(row=0, column=3, padx=6)

        self.refresh()

    def refresh(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        conn = get_conn()
        cur = conn.cursor()
        query = """
        SELECT pay.id, e.id as event_id, c.name as client, pay.amount, pay.payment_date, pay.method,
               p.name as package_name, e.event_date
        FROM payments pay
        JOIN events e ON pay.event_id = e.id
        JOIN clients c ON e.client_id = c.id
        JOIN packages p ON e.package_id = p.id
        ORDER BY pay.payment_date DESC
        """
        for row in cur.execute(query):
            ev_summary = f"Event #{row['event_id']} - {row['package_name']} on {row['event_date']}"
            self.tree.insert("", "end", values=(row["id"], ev_summary, row["client"], row["amount"], row["payment_date"], row["method"] or ""))
        conn.close()

    def add_payment(self):
        PaymentForm(self, "Add Payment", None, on_save=self.refresh)

    def edit_payment(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select a payment to edit.")
            return
        pay_id = self.tree.item(sel[0])["values"][0]
        PaymentForm(self, "Edit Payment", pay_id, on_save=self.refresh)

    def delete_payment(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Please select a payment to delete.")
            return
        pay_id = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirm Delete", "Delete selected payment?"):
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("DELETE FROM payments WHERE id=?", (pay_id,))
            conn.commit()
            conn.close()
            self.refresh()

class PaymentForm(ctk.CTkToplevel):
    def __init__(self, parent, title, payment_id=None, on_save=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("520x360")
        self.payment_id = payment_id
        self.on_save = on_save

        self.event_var = ctk.StringVar()
        self.amount_var = ctk.IntVar(value=0)
        self.date_var = ctk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))
        self.method_var = ctk.StringVar()
        self.notes_var = ctk.StringVar()

        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=16, weight="bold")).pack(pady=6)
        frm = ctk.CTkFrame(self)
        frm.pack(padx=12, pady=8, fill="both", expand=True)

        ctk.CTkLabel(frm, text="Event").pack(anchor="w", pady=(6,0))
        self.event_cb = ttk.Combobox(frm, state="readonly")
        self.event_cb.pack(fill="x", pady=4)

        ctk.CTkLabel(frm, text="Amount (PHP)").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.amount_var).pack(fill="x", pady=4)

        ctk.CTkLabel(frm, text="Payment Date (YYYY-MM-DD)").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.date_var).pack(fill="x", pady=4)

        ctk.CTkLabel(frm, text="Method").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.method_var).pack(fill="x", pady=4)

        ctk.CTkLabel(frm, text="Notes (optional)").pack(anchor="w", pady=(6,0))
        ctk.CTkEntry(frm, textvariable=self.notes_var).pack(fill="x", pady=4)

        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=12)
        ctk.CTkButton(btn_frame, text="Save", command=self.save).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy).pack(side="left", padx=6)

        self.load_events()
        if self.payment_id:
            self.load_payment()

    def load_events(self):
        conn = get_conn()
        cur = conn.cursor()
        q = """
        SELECT e.id as event_id, c.name as client, p.name as pkg_name, e.event_date
        FROM events e
        JOIN clients c ON e.client_id = c.id
        JOIN packages p ON e.package_id = p.id
        ORDER BY e.event_date DESC
        """
        rows = cur.execute(q).fetchall()
        conn.close()
        self.event_map = {}
        display = []
        for r in rows:
            key = f"#{r['event_id']} - {r['pkg_name']} ({r['client']}) on {r['event_date']}"
            display.append(key)
            self.event_map[key] = r['event_id']
        self.event_cb['values'] = display
        if display:
            self.event_cb.current(0)

    def load_payment(self):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM payments WHERE id=?", (self.payment_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            # find event display
            self.load_events()
            # find key in event_map whose value == row['event_id']
            found = None
            for k, v in self.event_map.items():
                if v == row["event_id"]:
                    found = k
                    break
            if found:
                try:
                    self.event_cb.current(list(self.event_map.keys()).index(found))
                except Exception:
                    pass
            self.amount_var.set(row["amount"])
            self.date_var.set(row["payment_date"])
            self.method_var.set(row["method"] or "")
            self.notes_var.set(row["notes"] or "")

    def save(self):
        event_display = self.event_cb.get()
        if not event_display:
            messagebox.showwarning("Validation", "Select an event first.")
            return
        event_id = self.event_map.get(event_display)
        try:
            amount = int(self.amount_var.get())
        except Exception:
            messagebox.showwarning("Validation", "Amount must be a number.")
            return
        payment_date = self.date_var.get().strip()
        try:
            datetime.strptime(payment_date, "%Y-%m-%d")
        except Exception:
            messagebox.showwarning("Validation", "Payment date must be YYYY-MM-DD.")
            return
        method = self.method_var.get().strip()
        notes = self.notes_var.get().strip()
        conn = get_conn()
        cur = conn.cursor()
        if self.payment_id:
            cur.execute("""UPDATE payments SET event_id=?, amount=?, payment_date=?, method=?, notes=? WHERE id=?""",
                        (event_id, amount, payment_date, method, notes, self.payment_id))
        else:
            cur.execute("""INSERT INTO payments (event_id, amount, payment_date, method, notes) VALUES (?, ?, ?, ?, ?)""",
                        (event_id, amount, payment_date, method, notes))
        conn.commit()
        conn.close()
        if self.on_save:
            self.on_save()
        self.destroy()

# --- Analytics Page ----------------------------------------------------------
class AnalyticsPage(BasePage):
    def __init__(self, master, app):
        super().__init__(master, app)
        header = ctk.CTkLabel(self, text="Analytics", font=ctk.CTkFont(size=18, weight="bold"))
        header.pack(pady=8)

        self.content = ctk.CTkFrame(self)
        self.content.pack(fill="both", expand=True, padx=12, pady=12)

        # Stats labels
        self.stat_clients = ctk.CTkLabel(self.content, text="Total Clients: -", anchor="w")
        self.stat_clients.pack(fill="x", pady=6)
        self.stat_events = ctk.CTkLabel(self.content, text="Total Events: -", anchor="w")
        self.stat_events.pack(fill="x", pady=6)
        self.stat_revenue = ctk.CTkLabel(self.content, text="Total Payments (Revenue): ₱ -", anchor="w")
        self.stat_revenue.pack(fill="x", pady=6)

        self.event_breakdown = ctk.CTkLabel(self.content, text="Events by Type:", anchor="w")
        self.event_breakdown.pack(fill="x", pady=8)

        self.breakdown_box = ctk.CTkTextbox(self.content, width=600, height=160)
        self.breakdown_box.pack(fill="both", expand=False, pady=6)

        ctk.CTkButton(self.content, text="Refresh Analytics", command=self.refresh).pack(pady=6)

        self.refresh()

    def refresh(self):
        conn = get_conn()
        cur = conn.cursor()
        total_clients = cur.execute("SELECT COUNT(*) as c FROM clients").fetchone()["c"]
        total_events = cur.execute("SELECT COUNT(*) as c FROM events").fetchone()["c"]
        total_revenue = cur.execute("SELECT COALESCE(SUM(amount),0) as s FROM payments").fetchone()["s"]
        # events by type
        breakdown_rows = cur.execute("SELECT event_type, COUNT(*) as c FROM events GROUP BY event_type").fetchall()
        conn.close()

        self.stat_clients.configure(text=f"Total Clients: {total_clients}")
        self.stat_events.configure(text=f"Total Events: {total_events}")
        self.stat_revenue.configure(text=f"Total Payments (Revenue): ₱{total_revenue}")

        self.breakdown_box.delete("0.0", "end")
        if breakdown_rows:
            for r in breakdown_rows:
                self.breakdown_box.insert("end", f"{r['event_type']}: {r['c']} events\n")
        else:
            self.breakdown_box.insert("end", "No events yet.\n")

# --- Main --------------------------------------------------------------------
def main():
    init_db()
    app = EventManagerApp()
    app.mainloop()

if __name__ == "__main__":
    main()
