"""
Database operations module for Project Nexus.
Handles all database interactions.
"""
import sqlite3
from contextlib import contextmanager
from tkinter import messagebox
from .config import INVENTORY_DB, SALES_DB


@contextmanager
def get_db_connection(db_path):
    """Context manager for database connections."""
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        yield conn
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Database error: {str(e)}")
        raise
    finally:
        if conn:
            conn.close()


def init_databases():
    """Initialize the SQLite databases with proper tables."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    category TEXT DEFAULT '',
                    date_added TEXT NOT NULL,
                    method TEXT NOT NULL
                )
            ''')
            cursor.execute("PRAGMA table_info(inventory)")
            columns = [col[1] for col in cursor.fetchall()]
            if 'category' not in columns:
                cursor.execute("ALTER TABLE inventory ADD COLUMN category TEXT DEFAULT ''")
            conn.commit()

        with get_db_connection(SALES_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    items TEXT NOT NULL,
                    total REAL NOT NULL,
                    money_entered REAL NOT NULL,
                    change REAL NOT NULL
                )
            ''')
            conn.commit()
    except Exception as e:
        messagebox.showerror("Initialization Error", f"Failed to initialize databases: {str(e)}")
        raise


def edit_inventory_item(item_name, new_qty, new_price):
    """Update an item in the inventory database."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE inventory
                SET quantity = ?, price = ?
                WHERE name = ?
            ''', (new_qty, new_price, item_name))
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to update item: {str(e)}")
        return False


def get_inventory_items():
    """Get all inventory items."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT name, quantity, price, category FROM inventory ORDER BY name')
            return cursor.fetchall()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to fetch inventory: {str(e)}")
        return []


def get_inventory_item(name):
    """Get a specific inventory item by name.
    Returns (name, quantity, price, category) or None if not found.
    Always returns exactly 4 values to ensure consistent unpacking.
    """
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            # Check if category column exists
            cursor.execute("PRAGMA table_info(inventory)")
            columns = [col[1] for col in cursor.fetchall()]
            has_category = 'category' in columns
            
            if has_category:
                # Select 4 columns including category
                cursor.execute('SELECT name, quantity, price, COALESCE(category, "") FROM inventory WHERE name = ?', (name,))
            else:
                # Select 3 columns and manually add empty category
                cursor.execute('SELECT name, quantity, price FROM inventory WHERE name = ?', (name,))
            
            result = cursor.fetchone()
            if result is None:
                return None
            
            # CRITICAL: Always ensure we return exactly 4 values
            # Convert to tuple and ensure it has exactly 4 elements
            if len(result) == 4:
                # Already has 4 values, return as-is but ensure types
                return (str(result[0]), int(result[1]), float(result[2]), str(result[3]))
            elif len(result) == 3:
                # Has 3 values, add empty category
                return (str(result[0]), int(result[1]), float(result[2]), '')
            else:
                # Unexpected - pad or truncate to 4
                values = list(result[:3]) if len(result) >= 3 else list(result)
                while len(values) < 4:
                    values.append('')
                return (str(values[0]), int(values[1]) if len(values) > 1 else 0, 
                       float(values[2]) if len(values) > 2 else 0.0, str(values[3]) if len(values) > 3 else '')
            
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to fetch item: {str(e)}")
        return None
    except (ValueError, TypeError) as e:
        # Handle type conversion errors gracefully
        try:
            # Try to return at least the name if possible
            if result and len(result) > 0:
                return (str(result[0]), 0, 0.0, '')
        except:
            pass
        return None
    except Exception as e:
        # Handle any other unexpected errors
        messagebox.showerror("Error", f"Unexpected error fetching item: {str(e)}")
        return None


def add_inventory_item(name, quantity, price, category='', date_added=None, method='manual'):
    """Add a new item to inventory."""
    try:
        from datetime import datetime
        if date_added is None:
            date_added = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO inventory (name, quantity, price, category, date_added, method)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (name, quantity, price, category, date_added, method))
            conn.commit()
            return True
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to add item: {str(e)}")
        return False


def update_inventory_quantity(name, new_quantity):
    """Update inventory quantity for an item."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE inventory
                SET quantity = ?
                WHERE name = ?
            ''', (new_quantity, name))
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to update quantity: {str(e)}")
        return False


def delete_inventory_item(name):
    """Delete an item from inventory."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM inventory WHERE name = ?', (name,))
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to delete item: {str(e)}")
        return False


def add_sale(date, items, total, money_entered, change):
    """Add a sale record."""
    try:
        with get_db_connection(SALES_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO sales (date, items, total, money_entered, change)
                VALUES (?, ?, ?, ?, ?)
            ''', (date, items, total, money_entered, change))
            conn.commit()
            return True
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to add sale: {str(e)}")
        return False


def check_item_exists(name):
    """Check if an item exists in inventory. Returns True if exists, False otherwise."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM inventory WHERE name = ?', (name,))
            return cursor.fetchone() is not None
    except sqlite3.Error:
        return False


def get_item_quantity_and_price(name):
    """Get quantity and price for an item. Returns (quantity, price) or None if not found."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT quantity, price FROM inventory WHERE name = ?', (name,))
            result = cursor.fetchone()
            if result:
                return (int(result[0]), float(result[1]))
            return None
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to fetch item: {str(e)}")
        return None


def search_inventory_items(search_term, include_category=False):
    """Search inventory items by name. Returns list of items matching search term."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            if include_category:
                cursor.execute('SELECT name, quantity, price, date_added, method FROM inventory WHERE LOWER(name) LIKE ?', ('%' + search_term.lower() + '%',))
            else:
                cursor.execute('SELECT name, quantity, price FROM inventory WHERE LOWER(name) LIKE ?', ('%' + search_term.lower() + '%',))
            return cursor.fetchall()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to search inventory: {str(e)}")
        return []


def get_all_inventory_for_display():
    """Get all inventory items for display (includes date_added and method)."""
    try:
        with get_db_connection(INVENTORY_DB) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT name, quantity, price, date_added, method FROM inventory ORDER BY name')
            return cursor.fetchall()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to fetch inventory: {str(e)}")
        return []


def get_sales_data(days=None):
    """Get sales data, optionally filtered by days."""
    try:
        from datetime import datetime, timedelta
        with get_db_connection(SALES_DB) as conn:
            cursor = conn.cursor()
            if days:
                cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute('''
                    SELECT date, items, total, money_entered, change
                    FROM sales
                    WHERE date >= ?
                    ORDER BY date DESC
                ''', (cutoff_date,))
            else:
                cursor.execute('''
                    SELECT date, items, total, money_entered, change
                    FROM sales
                    ORDER BY date DESC
                ''')
            return cursor.fetchall()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Failed to fetch sales: {str(e)}")
        return []

