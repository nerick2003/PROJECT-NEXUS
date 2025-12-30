"""
Inventory Management module for Project Nexus.
Handles all inventory-related operations.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from .database import (
    get_all_inventory_for_display, search_inventory_items,
    get_inventory_item, add_inventory_item, edit_inventory_item,
    delete_inventory_item, check_item_exists, get_db_connection
)
from .config import INVENTORY_DB, COLORS
from .ui_components import show_error, show_success, ask_yes_no, create_button, center_window


class InventoryManager:
    """Manages inventory operations and UI."""
    
    def __init__(self, root, colors, bg_color, text_color):
        self.root = root
        self.colors = colors
        self.bg_color = bg_color
        self.text_color = text_color
        self.tree = None
        self.search_var = None
        
    def show_screen(self):
        """Display the inventory management screen."""
        self._clear_window()
        
        main_frame = tk.Frame(self.root, bg=self.bg_color)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        sidebar_frame = tk.Frame(main_frame, bg="#2C2F33", width=200)
        sidebar_frame.pack(side="left", fill="y", padx=(0, 10))
        sidebar_frame.pack_propagate(False)

        sidebar_title = tk.Label(
            sidebar_frame,
            text="Inventory",
            font=("Arial", 18, "bold"),
            bg="#2C2F33",
            fg="#FFFFFF",
            pady=20
        )
        sidebar_title.pack()

        sidebar_buttons_frame = tk.Frame(sidebar_frame, bg="#2C2F33")
        sidebar_buttons_frame.pack(fill="x", padx=10)

        button_width = 18
        button_height = 2
        font_size = 11
        button_padx = 5

        def on_enter(e):
            if e.widget.original_color in [self.colors['primary'], self.colors['success']]:
                e.widget['background'] = self.colors['info']
            else:
                e.widget['background'] = self.colors['primary']

        def on_leave(e):
            e.widget['background'] = e.widget.original_color

        def create_sidebar_button(parent, text, command, color):
            btn = create_button(parent, text, command, color, width=button_width, height=button_height)
            btn.original_color = color
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
            btn.pack(fill="x", expand=True, pady=2, padx=button_padx)
            return btn

        # Store callbacks - will be set by parent
        self.on_scan_barcode = None
        self.on_add_item = None
        self.on_edit_item = None
        self.on_delete_item = None
        self.on_sales_record = None
        self.on_backup = None
        self.on_restore = None
        self.on_email_report = None
        self.on_generate_barcodes = None
        self.on_switch_mode = None

        create_sidebar_button(sidebar_buttons_frame, "Scan Barcode", lambda: self.on_scan_barcode() if self.on_scan_barcode else None, self.colors['info'])
        create_sidebar_button(sidebar_buttons_frame, "Add Item", lambda: self.on_add_item() if self.on_add_item else None, self.colors['primary'])
        create_sidebar_button(sidebar_buttons_frame, "Edit Item", lambda: self.on_edit_item() if self.on_edit_item else None, self.colors['warning'])
        create_sidebar_button(sidebar_buttons_frame, "Delete Item", lambda: self.on_delete_item() if self.on_delete_item else None, self.colors['danger'])
        create_sidebar_button(sidebar_buttons_frame, "Sales Record", lambda: self.on_sales_record() if self.on_sales_record else None, self.colors['secondary'])
        create_sidebar_button(sidebar_buttons_frame, "Backup", lambda: self.on_backup() if self.on_backup else None, self.colors['info'])
        create_sidebar_button(sidebar_buttons_frame, "Restore", lambda: self.on_restore() if self.on_restore else None, self.colors['warning'])
        create_sidebar_button(sidebar_buttons_frame, "Email Report", lambda: self.on_email_report() if self.on_email_report else None, self.colors['secondary'])
        create_sidebar_button(sidebar_buttons_frame, "Generate Barcodes", lambda: self.on_generate_barcodes() if self.on_generate_barcodes else None, self.colors['info'])
        create_sidebar_button(sidebar_buttons_frame, "Switch to Selling", lambda: self.on_switch_mode() if self.on_switch_mode else None, self.colors['primary'])

        logout_btn = create_button(
            sidebar_frame,
            "Logout",
            lambda: self.on_logout() if hasattr(self, 'on_logout') and self.on_logout else None,
            self.colors['danger'],
            width=button_width,
            height=button_height
        )
        logout_btn.original_color = self.colors['danger']
        logout_btn.pack(side="bottom", fill="x", padx=10, pady=10)

        content_frame = tk.Frame(main_frame, bg=self.bg_color)
        content_frame.pack(side="right", fill="both", expand=True)

        inv_title_frame = tk.Frame(content_frame, bg=self.bg_color)
        inv_title_frame.pack(fill="x", pady=(0, 10))

        inv_label = tk.Label(
            inv_title_frame,
            text="Inventory Management",
            font=("Arial", 20, "bold"),
            bg=self.bg_color,
            fg=self.text_color
        )
        inv_label.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(10, 0))

        self.search_var = tk.StringVar()
        inv_search_entry = ttk.Entry(
            inv_title_frame,
            textvariable=self.search_var,
            width=20,
            font=("Arial", 10, "bold"),
            style="TEntry"
        )
        inv_search_entry.grid(row=0, column=1, sticky="e", padx=(0, 10))

        def on_inv_search_focus_in(event):
            if inv_search_entry.get() == "Search items...":
                inv_search_entry.delete(0, tk.END)
                inv_search_entry.configure(foreground="#FFFFFF")

        def on_inv_search_focus_out(event):
            if not inv_search_entry.get():
                inv_search_entry.insert(0, "Search items...")
                inv_search_entry.configure(foreground="#888888")

        inv_search_entry.insert(0, "Search items...")
        inv_search_entry.bind("<FocusIn>", on_inv_search_focus_in)
        inv_search_entry.bind("<FocusOut>", on_inv_search_focus_out)
        on_inv_search_focus_out(None)

        self.tree = ttk.Treeview(content_frame, columns=("Name", "Quantity", "Price", "Date Added", "Method"), show="headings")
        for col in ("Name", "Quantity", "Price", "Date Added", "Method"):
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center")
        self.tree.pack(fill="both", expand=True)

        self.tree.tag_configure("oddrow", background="#36393F")
        self.tree.tag_configure("evenrow", background="#2C2F33")

        self.tree.bind("<Double-1>", lambda event: self.on_edit_item() if self.on_edit_item else None)

        def update_inventory_treeview(*args):
            search_term = self.search_var.get().lower()
            if search_term == "search items...":
                search_term = ""

            items = search_inventory_items(search_term, include_category=True)
            for row in self.tree.get_children():
                self.tree.delete(row)
            for i, item in enumerate(items):
                item = list(item)
                item[4] = item[4].upper()
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=item, tags=(tag,))

        self.search_var.trace_add("write", update_inventory_treeview)

        self.load_inventory()

    def load_inventory(self):
        """Load inventory items from the database."""
        try:
            items = get_all_inventory_for_display()

            self.tree.delete(*self.tree.get_children())
            for i, item in enumerate(items):
                item = list(item)
                item[4] = item[4].upper()
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=item, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")

    def add_item(self, prefill_name=None, method_used="manual"):
        """Add a new item to the inventory database."""
        add_window = tk.Toplevel(self.root)
        add_window.title("Add New Item")
        add_window.geometry("400x520")
        add_window.configure(bg="#2C2F33")
        add_window.resizable(False, False)
        add_window.attributes('-topmost', True)
        center_window(add_window)

        main_frame = tk.Frame(add_window, bg="#2C2F33", padx=30, pady=20)
        main_frame.pack(fill="both", expand=True)

        title_label = tk.Label(main_frame, text="Add New Item", font=("Arial", 20, "bold"),
                             bg="#2C2F33", fg="#00bfff")
        title_label.pack()

        subtitle_label = tk.Label(main_frame, text="Enter item details below",
                                font=("Arial", 10), bg="#2C2F33", fg="#808080")
        subtitle_label.pack(pady=(5, 0))

        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)

        form_frame = tk.Frame(main_frame, bg="#36393F", padx=20, pady=20)
        form_frame.pack(fill="x", pady=(0, 20))

        def create_input_field(parent, label_text, var):
            frame = tk.Frame(parent, bg="#36393F")
            frame.pack(fill="x", pady=8)

            label = tk.Label(frame, text=label_text, font=("Arial", 11, "bold"),
                           bg="#36393F", fg="white")
            label.pack(anchor="w")

            entry = ttk.Entry(frame, textvariable=var, width=30, font=("Arial", 11), justify='center')
            entry.pack(fill="x", pady=(5, 0))
            return entry

        name_var = tk.StringVar()
        if prefill_name:
            name_var.set(prefill_name)
        name_entry = create_input_field(form_frame, "📦 Item Name:", name_var)

        qty_var = tk.StringVar()
        qty_entry = create_input_field(form_frame, "🔢 Quantity:", qty_var)

        price_var = tk.StringVar()
        price_entry = create_input_field(form_frame, "💰 Price (₱):", price_var)

        def save_item():
            try:
                name = name_var.get().strip()
                qty = qty_var.get().strip()
                price = price_var.get().strip()
                date_added = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                if not name:
                    messagebox.showerror("Input Error", "Please enter an item name.")
                    return

                if not qty.isdigit() or int(qty) <= 0:
                    messagebox.showerror("Input Error", "Please enter a valid quantity (positive number).")
                    return

                if not price.replace('.', '', 1).isdigit() or float(price) <= 0:
                    messagebox.showerror("Input Error", "Please enter a valid price (positive number).")
                    return

                qty = int(qty)
                price = float(price)

                item_data = get_inventory_item(name)
                if item_data:
                    current_qty = item_data[1]
                    new_qty = current_qty + qty
                    with get_db_connection(INVENTORY_DB) as conn:
                        cursor = conn.cursor()
                        cursor.execute('''
                            UPDATE inventory
                            SET quantity = ?, price = ?, date_added = ?, method = ?
                            WHERE name = ?
                        ''', (new_qty, price, date_added, method_used, name))
                        conn.commit()
                else:
                    if not add_inventory_item(name, qty, price, '', date_added, method_used):
                        return

                self.load_inventory()
                add_window.destroy()
                show_success(self.root, "Item added successfully!")

            except ValueError as e:
                messagebox.showerror("Input Error", f"Invalid input: {str(e)}")
            except Exception as e:
                messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")

        button_frame = tk.Frame(main_frame, bg="#2C2F33")
        button_frame.pack(fill="x", pady=(0, 10))

        save_btn = create_button(button_frame, "Save Item", save_item, self.colors['success'], width=20, height=2)
        save_btn.pack(pady=10)

        cancel_btn = create_button(button_frame, "Cancel", add_window.destroy, self.colors['danger'], width=20, height=2)
        cancel_btn.pack()

        name_entry.focus_set()
        add_window.bind("<Return>", lambda e: save_item())
        add_window.bind("<Escape>", lambda e: add_window.destroy())

    def edit_item(self):
        """Edit an existing inventory item."""
        selected_item = self.tree.selection()
        if not selected_item:
            show_error(self.root, "Please select an item to edit.")
            return

        item_values = self.tree.item(selected_item, "values")
        if len(item_values) >= 5:
            item_name, item_qty, item_price, _, _ = item_values
        elif len(item_values) >= 3:
            item_name, item_qty, item_price = item_values[:3]
        else:
            show_error(self.root, "Invalid item data format.")
            return

        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Item")
        edit_window.geometry("420x370")
        edit_window.configure(bg=self.bg_color)
        edit_window.resizable(False, False)
        edit_window.attributes('-topmost', True)
        center_window(edit_window)

        main_frame = tk.Frame(edit_window, bg=self.bg_color, padx=24, pady=24)
        main_frame.pack(fill="both", expand=True)

        tk.Label(main_frame, text="Edit Item", font=("Arial", 20, "bold"),
                 bg=self.bg_color, fg="#00bfff").pack(pady=(0, 20))

        name_label = tk.Label(main_frame, text="📝 Item Name:", bg=self.bg_color, fg=self.text_color, anchor="w", font=("Arial", 11, "bold"))
        name_label.pack(fill="x")
        name_var = tk.StringVar(value=item_name)
        name_entry = ttk.Entry(main_frame, textvariable=name_var, width=32, font=("Arial", 11), justify='center')
        name_entry.pack(fill="x", pady=(0, 12))

        qty_label = tk.Label(main_frame, text="🔢 Quantity:", bg=self.bg_color, fg=self.text_color, anchor="w", font=("Arial", 11, "bold"))
        qty_label.pack(fill="x")
        qty_var = tk.StringVar(value=item_qty)
        qty_entry = ttk.Entry(main_frame, textvariable=qty_var, width=32, font=("Arial", 11), justify='center')
        qty_entry.pack(fill="x", pady=(0, 12))

        price_label = tk.Label(main_frame, text="₱ Price:", bg=self.bg_color, fg=self.text_color, anchor="w", font=("Arial", 11, "bold"))
        price_label.pack(fill="x")
        price_var = tk.StringVar(value=item_price)
        price_entry = ttk.Entry(main_frame, textvariable=price_var, width=32, font=("Arial", 11), justify='center')
        price_entry.pack(fill="x", pady=(0, 18))

        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=8)

        def save_changes():
            new_name = name_var.get().strip()
            new_qty = qty_var.get().strip()
            new_price = price_var.get().strip()
            if not new_name or not new_qty.isdigit() or not new_price.replace('.', '', 1).isdigit():
                messagebox.showerror("Input Error", "Please enter valid item details.")
                return
            new_qty = int(new_qty)
            new_price = float(new_price)
            edit_inventory_item(new_name, new_qty, new_price)
            self.load_inventory()
            edit_window.destroy()
            show_success(self.root, "Item updated successfully.")

        def cancel_edit():
            edit_window.destroy()

        button_frame = tk.Frame(main_frame, bg=self.bg_color)
        button_frame.pack(fill="x", pady=(10, 0))

        save_btn = create_button(button_frame, "💾 Save", save_changes, self.colors['success'], width=13)
        save_btn.pack(side="left", padx=10, ipadx=8, ipady=2)

        cancel_btn = create_button(button_frame, "Cancel", cancel_edit, self.colors['danger'], width=13)
        cancel_btn.pack(side="right", padx=10, ipadx=8, ipady=2)

        name_entry.focus_set()
        edit_window.bind("<Return>", lambda e: save_changes())
        edit_window.bind("<Escape>", lambda e: cancel_edit())

    def delete_item(self):
        """Delete an item from the inventory database."""
        selected_item = self.tree.selection()
        if not selected_item:
            show_error(self.root, "Please select an item to delete.")
            return

        item_values = self.tree.item(selected_item, "values")
        item_name = item_values[0]

        result = ask_yes_no(self.root, f"Are you sure you want to delete the item '{item_name}'?")
        if result == "yes":
            if delete_inventory_item(item_name):
                show_success(self.root, f"Item '{item_name}' deleted successfully.")
                self.load_inventory()

    def _clear_window(self):
        """Clear all widgets from the root window."""
        for widget in self.root.winfo_children():
            widget.destroy()

