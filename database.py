import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import random
import os

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "finance.db")

def get_connection():
    """Returns a connection to the SQLite database."""
    # Ensure database directory exists
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create transactions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('Income', 'Expense')),
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT
        )
    """)
    
    # Create budget table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budget (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL UNIQUE, -- Format: YYYY-MM
            budget_limit REAL NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()
    
    # Seed data if database is empty
    seed_database_if_empty()

# CRUD operations for Transactions
def add_transaction(date, type_, category, amount, description):
    """Adds a transaction record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO transactions (date, type, category, amount, description) VALUES (?, ?, ?, ?, ?)",
        (date, type_, category, amount, description)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_all_transactions(start_date=None, end_date=None, category=None, search=None):
    """Fetches transactions based on optional filters."""
    conn = get_connection()
    query = "SELECT * FROM transactions WHERE 1=1"
    params = []
    
    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)
    if category and category != "All":
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (description LIKE ? OR category LIKE ?)"
        search_param = f"%{search}%"
        params.append(search_param)
        params.append(search_param)
        
    query += " ORDER BY date DESC, id DESC"
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def get_transaction_by_id(tx_id):
    """Retrieves a single transaction by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions WHERE id = ?", (tx_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def update_transaction(tx_id, date, type_, category, amount, description):
    """Updates an existing transaction."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE transactions SET date = ?, type = ?, category = ?, amount = ?, description = ? WHERE id = ?",
        (date, type_, category, amount, description, tx_id)
    )
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    return rows_affected > 0

def delete_transaction(tx_id):
    """Deletes a transaction."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    return rows_affected > 0

# CRUD operations for Budgets
def set_budget(month, budget_limit):
    """Sets or updates the monthly budget limit (month format: YYYY-MM)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO budget (month, budget_limit) VALUES (?, ?) "
        "ON CONFLICT(month) DO UPDATE SET budget_limit = excluded.budget_limit",
        (month, budget_limit)
    )
    conn.commit()
    conn.close()

def get_budget(month):
    """Retrieves the budget limit for a specific month (YYYY-MM). Returns None if not set."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT budget_limit FROM budget WHERE month = ?", (month,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return row[0]
    return None

def get_all_budgets():
    """Retrieves all budgets as a DataFrame."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM budget ORDER BY month DESC", conn)
    conn.close()
    return df

# Database utilities and seeding
def clear_database():
    """Clears all data from tables."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions")
    cursor.execute("DELETE FROM budget")
    conn.commit()
    conn.close()

def seed_database_if_empty():
    """Seeds the database with 12 months of realistic synthetic financial data if it is empty."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if empty
    cursor.execute("SELECT COUNT(*) FROM transactions")
    count = cursor.fetchone()[0]
    
    if count > 0:
        conn.close()
        return  # Database is already populated
        
    print("Database is empty. Seeding with 12 months of synthetic data...")
    
    # Define categories
    categories = {
        "Income": ["Salary", "Freelance", "Investment", "Miscellaneous"],
        "Expense": ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Education", "Miscellaneous"]
    }
    
    # Generate data starting 12 months ago up to today
    today = datetime.today()
    start_date = today - timedelta(days=365)
    
    transactions_to_insert = []
    budgets_to_insert = []
    
    # Set of months to generate budgets for
    months_seen = set()
    
    current_date = start_date
    while current_date <= today:
        month_str = current_date.strftime("%Y-%m")
        day_of_month = current_date.day
        
        # Add budget for this month if not already created
        if month_str not in months_seen:
            months_seen.add(month_str)
            # Default budget of 3000
            budgets_to_insert.append((month_str, 3200.00))
            
        # --- Income generation ---
        # Monthly salary on the 1st
        if day_of_month == 1:
            # Let's say salary is between 4800 and 5200
            amount = round(random.uniform(4900, 5200), 2)
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Income",
                "Salary",
                amount,
                "Monthly Corporate Salary"
            ))
            
        # Side income (freelance / investments) once a month around the 15th
        if day_of_month == 15 and random.random() < 0.8:
            cat = random.choice(["Freelance", "Investment"])
            amount = round(random.uniform(250, 750), 2)
            desc = "Freelance web development" if cat == "Freelance" else "Dividend Payout"
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Income",
                cat,
                amount,
                desc
            ))
            
        # --- Expense generation ---
        # Rent / mortgage on the 2nd
        if day_of_month == 2:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Bills",
                1400.00,
                "Rent Payment"
            ))
            
        # Utility and internet bills on the 5th
        if day_of_month == 5:
            # Electric/Water
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Bills",
                round(random.uniform(120, 180), 2),
                "Electricity & Water Utility"
            ))
            # Internet/Phone
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Bills",
                85.00,
                "High Speed Internet & Mobile Plan"
            ))
            
        # Weekly Groceries (Food) - say every Saturday (weekday() == 5)
        if current_date.weekday() == 5:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Food",
                round(random.uniform(90, 150), 2),
                "Weekly Grocery Run"
            ))
            
        # Mid-week food/dining out (Food) - occasionally on Wednesdays (weekday() == 2)
        if current_date.weekday() == 2 and random.random() < 0.6:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Food",
                round(random.uniform(25, 70), 2),
                "Dinner with friends" if random.random() < 0.5 else "Lunch Takeout"
            ))
            
        # Transport - commuter pass or gas throughout the month (e.g. 10th and 24th)
        if day_of_month in [10, 24]:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Transport",
                round(random.uniform(40, 70), 2),
                "Gas Station refill" if random.random() < 0.7 else "Monthly Transit Pass Top-up"
            ))
            
        # Shopping - once or twice a month, varying sizes
        if day_of_month == 18 and random.random() < 0.7:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Shopping",
                round(random.uniform(80, 250), 2),
                "Apparel & Shoes" if random.random() < 0.6 else "Electronics Purchase"
            ))
            
        # Entertainment - movies, concerts, subscriptions (Netflix on the 12th)
        if day_of_month == 12:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Entertainment",
                19.99,
                "Netflix Subscription"
            ))
        if current_date.weekday() == 6 and random.random() < 0.4:  # Sundays
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Entertainment",
                round(random.uniform(30, 90), 2),
                "Cinema Tickets" if random.random() < 0.5 else "Weekend Trip / Concert"
            ))
            
        # Education - online courses, books, learning materials (occasional)
        if day_of_month == 8 and random.random() < 0.3:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Education",
                round(random.uniform(40, 120), 2),
                "Online Course Subscription" if random.random() < 0.5 else "Technical Books"
            ))
            
        # Miscellaneous - small elements on random days
        if day_of_month in [14, 28] and random.random() < 0.5:
            transactions_to_insert.append((
                current_date.strftime("%Y-%m-%d"),
                "Expense",
                "Miscellaneous",
                round(random.uniform(15, 60), 2),
                "Laundry service" if random.random() < 0.5 else "Miscellaneous repairs"
            ))
            
        current_date += timedelta(days=1)
        
    # Bulk insert
    cursor.executemany(
        "INSERT INTO transactions (date, type, category, amount, description) VALUES (?, ?, ?, ?, ?)",
        transactions_to_insert
    )
    cursor.executemany(
        "INSERT OR IGNORE INTO budget (month, budget_limit) VALUES (?, ?)",
        budgets_to_insert
    )
    
    conn.commit()
    conn.close()
    print(f"Successfully seeded database with {len(transactions_to_insert)} transactions!")
