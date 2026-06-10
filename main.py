import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import csv
import random


# ================= DATABASE =================
class Database:
    def __init__(self):
        self.conn = sqlite3.connect("budget_pro.db")
        self.cursor = self.conn.cursor()

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            category TEXT,
            amount REAL,
            date TEXT
        )
        """)
        self.conn.commit()

    def add(self, t_type, category, amount, date):
        self.cursor.execute("""
            INSERT INTO transactions (type, category, amount, date)
            VALUES (?, ?, ?, ?)
        """, (t_type, category, amount, date))
        self.conn.commit()

    def fetch_all(self):
        self.cursor.execute("SELECT * FROM transactions ORDER BY id DESC")
        return self.cursor.fetchall()

    def search(self, keyword):
        self.cursor.execute("""
            SELECT * FROM transactions
            WHERE category LIKE ? OR type LIKE ?
            ORDER BY id DESC
        """, (f"%{keyword}%", f"%{keyword}%"))
        return self.cursor.fetchall()

    def delete_all(self):
        self.cursor.execute("DELETE FROM transactions")
        self.conn.commit()


# ================= APP =================
class BudgetApp:
    def __init__(self, root):
        self.db = Database()
        self.root = root
        self.root.title("💼 Budget Tracker Pro")
        self.root.geometry("1050x650")

        self.setup_ui()
        self.load_data()

    # ================= UI =================
    def setup_ui(self):

        header = tk.Label(self.root, text="💼 Financial Dashboard",
                          font=("Arial", 22, "bold"))
        header.pack(pady=10)

        # ===== KPI =====
        kpi_frame = tk.Frame(self.root)
        kpi_frame.pack()

        self.income_lbl = self.kpi_card(kpi_frame, "Income", "#2ecc71")
        self.expense_lbl = self.kpi_card(kpi_frame, "Expense", "#e74c3c")
        self.balance_lbl = self.kpi_card(kpi_frame, "Balance", "#3498db")
        self.saving_lbl = self.kpi_card(kpi_frame, "Savings %", "#9b59b6")

        # ===== INPUT =====
        input_frame = tk.LabelFrame(self.root, text="Add Transaction")
        input_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(input_frame, text="Type").grid(row=0, column=0)
        self.type_box = ttk.Combobox(input_frame, values=["Income", "Expense"])
        self.type_box.current(0)
        self.type_box.grid(row=0, column=1)

        ttk.Label(input_frame, text="Category").grid(row=0, column=2)
        self.category_entry = ttk.Entry(input_frame)
        self.category_entry.grid(row=0, column=3)

        ttk.Label(input_frame, text="Amount").grid(row=0, column=4)
        self.amount_entry = ttk.Entry(input_frame)
        self.amount_entry.grid(row=0, column=5)

        ttk.Label(input_frame, text="Date (YYYY-MM-DD)").grid(row=0, column=6)
        self.date_entry = ttk.Entry(input_frame)
        self.date_entry.grid(row=0, column=7)

        ttk.Button(input_frame, text="Add", command=self.add).grid(row=0, column=8, padx=5)
        ttk.Button(input_frame, text="Delete All", command=self.delete_all).grid(row=0, column=9, padx=5)

        # ===== EXTRA BUTTONS =====
        ttk.Button(input_frame, text="Demo Data", command=self.demo_data).grid(row=1, column=0)
        ttk.Button(input_frame, text="Export CSV", command=self.export_csv).grid(row=1, column=1)

        # ===== SEARCH + MONTH FILTER =====
        search_frame = tk.Frame(self.root)
        search_frame.pack(fill="x", padx=20)

        tk.Label(search_frame, text="🔎 Search").pack(side="left")
        self.search_entry = ttk.Entry(search_frame)
        self.search_entry.pack(side="left", padx=5)

        ttk.Button(search_frame, text="Search", command=self.search).pack(side="left")
        ttk.Button(search_frame, text="Reset", command=self.load_data).pack(side="left")

        # MONTH FILTER
        tk.Label(search_frame, text="📅 Month (YYYY-MM)").pack(side="left", padx=10)
        self.month_entry = ttk.Entry(search_frame, width=10)
        self.month_entry.pack(side="left")

        ttk.Button(search_frame, text="Filter Month", command=self.filter_month).pack(side="left")

        # ===== TABLE =====
        columns = ("ID", "Type", "Category", "Amount", "Date")

        self.tree = ttk.Treeview(self.root, columns=columns, show="headings")

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)

        self.tree.pack(fill="both", expand=True, padx=20, pady=20)

    # ================= KPI =================
    def kpi_card(self, parent, title, color):
        frame = tk.Frame(parent, bg=color, width=200, height=80)
        frame.pack(side="left", padx=10, pady=10)

        label = tk.Label(frame, text=f"{title}\n0",
                         bg=color, fg="white",
                         font=("Arial", 14, "bold"))
        label.place(relx=0.5, rely=0.5, anchor="center")
        return label

    # ================= ADD =================
    def add(self):
        t_type = self.type_box.get()
        category = self.category_entry.get()
        amount = self.amount_entry.get()
        date = self.date_entry.get()

        if not category or not amount or not date:
            messagebox.showerror("Error", "All fields required")
            return

        try:
            amount = float(amount)
        except:
            messagebox.showerror("Error", "Invalid amount")
            return

        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Error", "Date must be YYYY-MM-DD")
            return

        self.db.add(t_type, category, amount, date)

        self.category_entry.delete(0, tk.END)
        self.amount_entry.delete(0, tk.END)
        self.date_entry.delete(0, tk.END)

        self.load_data()

    # ================= LOAD =================
    def load_data(self):
        rows = self.db.fetch_all()
        self.populate(rows)

    # ================= SEARCH =================
    def search(self):
        key = self.search_entry.get()
        rows = self.db.search(key)
        self.populate(rows)

    # ================= MONTH FILTER =================
    def filter_month(self):
        month = self.month_entry.get()

        if not month:
            messagebox.showerror("Error", "Enter month like YYYY-MM")
            return

        rows = self.db.fetch_all()
        filtered = [r for r in rows if r[4].startswith(month)]
        self.populate(filtered)

    # ================= POPULATE =================
    def populate(self, rows):
        for i in self.tree.get_children():
            self.tree.delete(i)

        income = 0
        expense = 0

        for row in rows:
            self.tree.insert("", "end", values=row)

            if row[1] == "Income":
                income += row[3]
            else:
                expense += row[3]

        balance = income - expense
        savings = (balance / income * 100) if income > 0 else 0

        self.income_lbl.config(text=f"Income\n{income:.2f}")
        self.expense_lbl.config(text=f"Expense\n{expense:.2f}")
        self.balance_lbl.config(text=f"Balance\n{balance:.2f}")
        self.saving_lbl.config(text=f"Savings %\n{savings:.1f}%")

    # ================= DELETE =================
    def delete_all(self):
        if messagebox.askyesno("Confirm", "Delete all data?"):
            self.db.delete_all()
            self.load_data()

    # ================= EXPORT =================
    def export_csv(self):
        rows = self.db.fetch_all()

        file = filedialog.asksaveasfilename(defaultextension=".csv")
        if not file:
            return

        with open(file, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Type", "Category", "Amount", "Date"])
            writer.writerows(rows)

        messagebox.showinfo("Success", "CSV Exported Successfully!")

    # ================= DEMO DATA =================
    def demo_data(self):
        income_cats = ["Salary", "Freelance", "Bonus"]
        expense_cats = ["Rent", "Food", "Transport", "Bills", "Shopping"]

        for _ in range(100):
            if random.choice(["Income", "Expense"]) == "Income":
                t_type = "Income"
                category = random.choice(income_cats)
                amount = random.randint(500, 5000)
            else:
                t_type = "Expense"
                category = random.choice(expense_cats)
                amount = random.randint(50, 1500)

            date = f"2026-06-{random.randint(1, 28)}"

            self.db.add(t_type, category, amount, date)

        self.load_data()
        messagebox.showinfo("Demo", "100 sample transactions added!")


# ================= RUN =================
if __name__ == "__main__":
    root = tk.Tk()
    app = BudgetApp(root)
    root.mainloop()