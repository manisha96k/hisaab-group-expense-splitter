"""A small Tkinter front end for the Hisaab group expense splitter."""

import tkinter as tk
from tkinter import messagebox, ttk

from balances import get_balances, get_settle_up
from expenses import add_expense, get_expenses
from groups import get_all_groups, get_group_members
from reports import total_spending


class HisaabApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hisaab - Group Expense Splitter")
        self.geometry("980x680")
        self.minsize(820, 560)
        self.configure(bg="#f3f6f8")
        self.groups = []
        self.member_lookup = {}
        self._build_ui()
        self._load_groups()

    def _build_ui(self):
        header = tk.Frame(self, bg="#17324d", padx=22, pady=15)
        header.pack(fill="x")
        tk.Label(header, text="Hisaab", bg="#17324d", fg="white", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(header, text="Group expense splitter", bg="#17324d", fg="#d5e4f2", font=("Segoe UI", 10)).pack(anchor="w")

        main = ttk.Frame(self, padding=18)
        main.pack(fill="both", expand=True)
        toolbar = ttk.Frame(main)
        toolbar.pack(fill="x", pady=(0, 12))
        ttk.Label(toolbar, text="Group:").pack(side="left")
        self.group_box = ttk.Combobox(toolbar, state="readonly", width=32)
        self.group_box.pack(side="left", padx=(8, 10))
        self.group_box.bind("<<ComboboxSelected>>", self._refresh)
        ttk.Button(toolbar, text="Refresh", command=self._refresh).pack(side="left")
        self.total_label = ttk.Label(toolbar, text="Total spending: ₹0.00", font=("Segoe UI", 10, "bold"))
        self.total_label.pack(side="right")

        self.tabs = ttk.Notebook(main)
        self.tabs.pack(fill="both", expand=True)
        self.expense_tab = ttk.Frame(self.tabs, padding=14)
        self.balance_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.expense_tab, text="Expenses")
        self.tabs.add(self.balance_tab, text="Balances & Settle-up")
        self._build_expense_tab()
        self._build_balance_tab()
        self.status = ttk.Label(main, text="Ready", anchor="w")
        self.status.pack(fill="x", pady=(10, 0))

    def _build_expense_tab(self):
        form = ttk.LabelFrame(self.expense_tab, text="Add expense", padding=12)
        form.pack(fill="x")
        self.title_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Food")
        self.amount_var = tk.StringVar()
        self.payer_var = tk.StringVar()
        self.split_var = tk.StringVar(value="equal")
        self.split_data_var = tk.StringVar()
        fields = [
            ("Title", ttk.Entry(form, textvariable=self.title_var, width=24)),
            ("Category", ttk.Combobox(form, textvariable=self.category_var, values=["Food", "Travel", "Stay", "Shopping", "Other"], state="readonly", width=15)),
            ("Amount ₹", ttk.Entry(form, textvariable=self.amount_var, width=14)),
            ("Paid by", ttk.Combobox(form, textvariable=self.payer_var, state="readonly", width=18)),
            ("Split", ttk.Combobox(form, textvariable=self.split_var, values=["equal", "exact", "percent"], state="readonly", width=12)),
            ("Amounts / %", ttk.Entry(form, textvariable=self.split_data_var, width=26)),
        ]
        for index, (label, widget) in enumerate(fields):
            column = index % 3
            row = (index // 3) * 2
            ttk.Label(form, text=label).grid(row=row, column=column, sticky="w", padx=5, pady=(3, 0))
            widget.grid(row=row + 1, column=column, sticky="ew", padx=5, pady=(0, 7))
            form.columnconfigure(column, weight=1)
        ttk.Label(form, text="Exact/percent: enter one comma-separated value per member, in member order.").grid(row=4, column=0, columnspan=2, sticky="w", padx=5)
        ttk.Button(form, text="Save expense", command=self._save_expense).grid(row=4, column=2, sticky="e", padx=5, pady=5)

        table_frame = ttk.LabelFrame(self.expense_tab, text="Expense history", padding=8)
        table_frame.pack(fill="both", expand=True, pady=(14, 0))
        columns = ("date", "title", "category", "amount", "payer", "split")
        self.expense_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
        headings = {"date": "Date", "title": "Title", "category": "Category", "amount": "Amount ₹", "payer": "Paid by", "split": "Split"}
        widths = {"date": 100, "title": 200, "category": 110, "amount": 110, "payer": 140, "split": 90}
        for col in columns:
            self.expense_tree.heading(col, text=headings[col])
            self.expense_tree.column(col, width=widths[col], anchor="w")
        self.expense_tree.pack(fill="both", expand=True)

    def _build_balance_tab(self):
        columns = ("name", "paid", "share", "balance")
        self.balance_tree = ttk.Treeview(self.balance_tab, columns=columns, show="headings", height=10)
        labels = {"name": "Member", "paid": "Paid ₹", "share": "Share ₹", "balance": "Balance ₹ (+ receive / - owe)"}
        for col in columns:
            self.balance_tree.heading(col, text=labels[col])
            self.balance_tree.column(col, width=190, anchor="w")
        self.balance_tree.pack(fill="both", expand=True)
        settle_frame = ttk.LabelFrame(self.balance_tab, text="Suggested settle-up payments", padding=8)
        settle_frame.pack(fill="x", pady=(14, 0))
        self.settle_list = tk.Listbox(settle_frame, height=6, font=("Segoe UI", 10))
        self.settle_list.pack(fill="x")

    def _selected_group_id(self):
        index = self.group_box.current()
        return self.groups[index]["group_id"] if 0 <= index < len(self.groups) else None

    def _load_groups(self):
        try:
            self.groups = get_all_groups()
            self.group_box["values"] = [group["group_name"] for group in self.groups]
            if self.groups:
                self.group_box.current(0)
                self._refresh()
            else:
                self.status.configure(text="No groups found. Add a group to the database first.")
        except Exception as exc:
            messagebox.showerror("Database error", str(exc))

    def _refresh(self, _event=None):
        group_id = self._selected_group_id()
        if group_id is None:
            return
        try:
            members = get_group_members(group_id)
            self.member_lookup = {member["member_name"]: member["member_id"] for member in members}
            self.payer_box_values = list(self.member_lookup)
            self.payer_var.set(self.payer_box_values[0] if self.payer_box_values else "")
            # Update the payer combobox created in the expense form.
            for child in self.expense_tab.winfo_children():
                for widget in child.winfo_children():
                    if isinstance(widget, ttk.Combobox) and widget.cget("textvariable") == str(self.payer_var):
                        widget["values"] = self.payer_box_values

            for tree in (self.expense_tree, self.balance_tree):
                for item in tree.get_children():
                    tree.delete(item)
            for expense in get_expenses(group_id):
                self.expense_tree.insert("", "end", values=(expense["expense_date"], expense["title"], expense["category"], f'{expense["amount"]:.2f}', expense["paid_by"], expense["split_type"]))
            balances = get_balances(group_id)
            for row in balances:
                self.balance_tree.insert("", "end", values=(row["member_name"], f'{row["paid"]:.2f}', f'{row["share"]:.2f}', f'{row["balance"]:+.2f}'))
            self.settle_list.delete(0, tk.END)
            settlements = get_settle_up(group_id)
            if settlements:
                for payment in settlements:
                    self.settle_list.insert(tk.END, f'{payment["from_name"]} pays {payment["to_name"]} ₹{payment["amount"]:.2f}')
            else:
                self.settle_list.insert(tk.END, "Everyone is settled.")
            self.total_label.configure(text=f"Total spending: ₹{total_spending(group_id):.2f}")
            self.status.configure(text=f"Loaded {len(members)} group members.")
        except Exception as exc:
            messagebox.showerror("Could not refresh", str(exc))

    def _save_expense(self):
        group_id = self._selected_group_id()
        payer_id = self.member_lookup.get(self.payer_var.get())
        if group_id is None or payer_id is None:
            messagebox.showwarning("Select group members", "Choose a group that has members.")
            return
        split_type = self.split_var.get()
        members = list(self.member_lookup.values())
        try:
            if split_type == "equal":
                split_data = members
            else:
                raw_values = [value.strip() for value in self.split_data_var.get().split(",") if value.strip()]
                if len(raw_values) != len(members):
                    raise ValueError(f"Enter exactly {len(members)} values in this order: {', '.join(self.member_lookup)}")
                split_data = dict(zip(members, raw_values))
            expense_id = add_expense(
                group_id,
                payer_id,
                self.title_var.get(),
                self.category_var.get(),
                self.amount_var.get(),
                split_type,
                split_data,
            )
            messagebox.showinfo("Saved", f"Expense #{expense_id} saved.")
            self.title_var.set("")
            self.amount_var.set("")
            self.split_data_var.set("")
            self._refresh()
        except Exception as exc:
            messagebox.showerror("Could not save expense", str(exc))


if __name__ == "__main__":
    HisaabApp().mainloop()
