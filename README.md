# Hisaab Group Expense Splitter

A Python and MySQL project for recording group expenses, splitting them fairly, tracking balances, and suggesting settle-up payments.

## Features

- Members and groups stored in MySQL
- Equal, exact, and percentage expense splits
- Paisa-accurate calculations using Python `Decimal`
- Group balance and settle-up calculations
- Settlement records
- Spending summary reports
- Username registration and login with salted password hashes
- Tkinter dashboard for expenses, balances, reports, and member/group management

## Requirements

- Python 3.10 or newer
- MySQL Server 8.0.16 or newer

## Setup on Windows PowerShell

1. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` in place of `python` in the commands below.

2. Install the Python packages:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Create the database tables:

   ```powershell
   cmd /c "mysql -u root -p < schema.sql"
   ```

4. Copy `.env.example` to `.env` and set `DB_PASSWORD` to your local MySQL password. Keep `.env` private.

5. Add the demo group and members:

   ```powershell
   python seed_data.py
   ```

6. Start the app and create an account from the login screen:

   ```powershell
   python app.py
   ```

   Choose **Create a new account**, register a username and password, then log in. The database schema creates the `users` table along with the expense tables.

## Main Python modules

- `db.py`: MySQL connection and query helpers
- `auth.py`: account registration and login
- `app.py`: Tkinter login, dashboard, and screens
- `seed_data.py`: creates the Goa Trip demo data
- `splitting.py`: equal, exact, and percentage split calculations
- `expenses.py`: records expenses and reads expense shares
- `balances.py`: calculates balances and settle-up suggestions
- `settlements.py`: records payments between group members
- `reports.py`: group spending reports

## Demo commands

Run these from the project folder after setup:

```powershell
python -c "from expenses import add_expense; print(add_expense(1, 1, 'Goa Hotel', 'Stay', '8000.00', 'equal', [1,2,3,4]))"
python -c "from balances import get_balances, get_settle_up; print(get_balances(1)); print(get_settle_up(1))"
```

The demo expense command is intended for a fresh database. Running it more than once adds another expense.
