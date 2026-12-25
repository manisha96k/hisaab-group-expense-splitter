"""A small Tkinter front end for the Hisaab group expense splitter."""

import tkinter as tk
from tkinter import messagebox, ttk

from balances import get_balances, get_settle_up
from expenses import add_expense, get_expenses
from groups import add_member, add_member_to_group, create_group, get_all_groups, get_group_members
from reports import (
    biggest_expenses,
    member_paid_and_share,
    spending_by_category,
    spending_by_day,
    total_spending,
)
from settlements import record_settlement
from db import get_connection


class HisaabApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hisaab - Group Expense Splitter")
        self.geometry("980x680")
        self.minsize(820, 560)
        self.configure(bg="#f3f6f8")
        self.groups = []
        self.member_lookup = {}
        self.all_members = []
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
        ttk.Button(toolbar, text="Manage members / groups", command=self._open_manage_window).pack(side="left", padx=8)
        self.total_label = ttk.Label(toolbar, text="Total spending: ₹0.00", font=("Segoe UI", 10, "bold"))
        self.total_label.pack(side="right")

        self.tabs = ttk.Notebook(main)
        self.tabs.pack(fill="both", expand=True)
        self.expense_tab = ttk.Frame(self.tabs, padding=14)
        self.balance_tab = ttk.Frame(self.tabs, padding=14)
        self.report_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.expense_tab, text="Expenses")
        self.tabs.add(self.balance_tab, text="Balances & Settle-up")
        self.tabs.add(self.report_tab, text="Reports")
        self._build_expense_tab()
        self._build_balance_tab()
        self._build_report_tab()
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
        ttk.Button(settle_frame, text="Record selected payment", command=self._record_selected_payment).pack(anchor="e", pady=(8, 0))
        self.current_settlements = []

    def _build_report_tab(self):
        toolbar = ttk.Frame(self.report_tab)
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="Refresh reports", command=self._refresh_reports).pack(side="left")
        self.report_text = tk.Text(self.report_tab, wrap="word", height=22, font=("Segoe UI", 10), state="disabled")
        self.report_text.pack(fill="both", expand=True)

    def _selected_group_id(self):
        index = self.group_box.current()
        return self.groups[index]["group_id"] if 0 <= index < len(self.groups) else None

    def _open_manage_window(self):
        window = tk.Toplevel(self)
        window.title("Manage members and groups")
        window.geometry("520x410")
        window.transient(self)
        body = ttk.Frame(window, padding=16)
        body.pack(fill="both", expand=True)

        member_box = ttk.LabelFrame(body, text="Add member", padding=10)
        member_box.pack(fill="x", pady=(0, 12))
        name_var, phone_var = tk.StringVar(), tk.StringVar()
        ttk.Label(member_box, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Entry(member_box, textvariable=name_var, width=24).grid(row=1, column=0, padx=(0, 10), sticky="ew")
        ttk.Label(member_box, text="10-digit phone").grid(row=0, column=1, sticky="w")
        ttk.Entry(member_box, textvariable=phone_var, width=18).grid(row=1, column=1, padx=(0, 10), sticky="ew")

        group_box = ttk.LabelFrame(body, text="Create group", padding=10)
        group_box.pack(fill="x", pady=(0, 12))
        group_name_var = tk.StringVar()
        ttk.Label(group_box, text="Group name").pack(side="left")
        ttk.Entry(group_box, textvariable=group_name_var, width=28).pack(side="left", padx=8)

        add_box = ttk.LabelFrame(body, text="Add member to selected group", padding=10)
        add_box.pack(fill="x")
        self.manage_member_var = tk.StringVar()
        self.manage_member_box = ttk.Combobox(add_box, textvariable=self.manage_member_var, state="readonly", width=24)
        self.manage_member_box.pack(side="left", padx=(0, 10))

        def reload_members():
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)
            try:
                cursor.execute("SELECT member_id, member_name, phone FROM members ORDER BY member_name")
                self.all_members = cursor.fetchall()
            finally:
                cursor.close()
                connection.close()
            self.manage_member_box["values"] = [f"{m['member_name']} ({m['phone']})" for m in self.all_members]
            if self.all_members:
                self.manage_member_box.current(0)

        def save_member():
            try:
                add_member(name_var.get(), phone_var.get())
                reload_members()
                name_var.set("")
                phone_var.set("")
                messagebox.showinfo("Member added", "Member saved.", parent=window)
            except Exception as exc:
                messagebox.showerror("Could not add member", str(exc), parent=window)

        def save_group():
            try:
                group_id = create_group(group_name_var.get())
                self._load_groups()
                self.group_box.set(next(g["group_name"] for g in self.groups if g["group_id"] == group_id))
                group_name_var.set("")
                messagebox.showinfo("Group created", "Group saved. Add members below.", parent=window)
            except Exception as exc:
                messagebox.showerror("Could not create group", str(exc), parent=window)

        def add_selected_member():
            group_id = self._selected_group_id()
            index = self.manage_member_box.current()
            if group_id is None or not (0 <= index < len(self.all_members)):
                messagebox.showwarning("Choose items", "Choose a group and member.", parent=window)
                return
            try:
                add_member_to_group(group_id, self.all_members[index]["member_id"])
                self._refresh()
                messagebox.showinfo("Member added to group", "Group membership saved.", parent=window)
            except Exception as exc:
                messagebox.showerror("Could not add to group", str(exc), parent=window)

        ttk.Button(member_box, text="Add member", command=save_member).grid(row=1, column=2)
        ttk.Button(group_box, text="Create group", command=save_group).pack(side="left")
        ttk.Button(add_box, text="Add to selected group", command=add_selected_member).pack(side="left")
        try:
            reload_members()
        except Exception as exc:
            messagebox.showerror("Could not load members", str(exc), parent=window)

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
            self.current_settlements = get_settle_up(group_id)
            if self.current_settlements:
                for payment in self.current_settlements:
                    self.settle_list.insert(tk.END, f'{payment["from_name"]} pays {payment["to_name"]} ₹{payment["amount"]:.2f}')
            else:
                self.settle_list.insert(tk.END, "Everyone is settled.")
            self.total_label.configure(text=f"Total spending: ₹{total_spending(group_id):.2f}")
            self._refresh_reports()
            self.status.configure(text=f"Loaded {len(members)} group members.")
        except Exception as exc:
            messagebox.showerror("Could not refresh", str(exc))

    def _refresh_reports(self):
        group_id = self._selected_group_id()
        if group_id is None:
            return
        try:
            lines = [f"Total spending: ₹{total_spending(group_id):.2f}", "", "Spending by category:"]
            categories = spending_by_category(group_id)
            lines.extend([f"  {row['category']}: ₹{row['total']:.2f}" for row in categories] or ["  No expenses yet."])
            lines.extend(["", "Member paid and share:"])
            for row in member_paid_and_share(group_id):
                lines.append(f"  {row['member_name']}: paid ₹{row['paid']:.2f}, share ₹{row['share']:.2f}")
            lines.extend(["", "Three biggest expenses:"])
            for row in biggest_expenses(group_id):
                lines.append(f"  {row['expense_date']} | {row['title']} | ₹{row['amount']:.2f} | paid by {row['paid_by']}")
            if not biggest_expenses(group_id):
                lines.append("  No expenses yet.")
            lines.extend(["", "Spending by day:"])
            for row in spending_by_day(group_id):
                lines.append(f"  {row['expense_date']}: ₹{row['total']:.2f}")
            self.report_text.configure(state="normal")
            self.report_text.delete("1.0", tk.END)
            self.report_text.insert("1.0", "\n".join(lines))
            self.report_text.configure(state="disabled")
        except Exception as exc:
            messagebox.showerror("Could not load reports", str(exc))

    def _record_selected_payment(self):
        selection = self.settle_list.curselection()
        if not selection or selection[0] >= len(self.current_settlements):
            messagebox.showinfo("Select payment", "Select a suggested payment first.")
            return
        payment = self.current_settlements[selection[0]]
        try:
            settlement_id = record_settlement(
                self._selected_group_id(),
                payment["from"],
                payment["to"],
                payment["amount"],
            )
            messagebox.showinfo("Payment recorded", f"Settlement #{settlement_id} recorded.")
            self._refresh()
        except Exception as exc:
            messagebox.showerror("Could not record payment", str(exc))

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
