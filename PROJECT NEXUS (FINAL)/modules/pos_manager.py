"""
Point of Sale (POS) Management module for Project Nexus.
Handles selling, cart, and checkout operations.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import os
from .database import (
    get_all_inventory_for_display, search_inventory_items,
    get_item_quantity_and_price, get_db_connection, add_sale
)
from .config import INVENTORY_DB, SALES_DB, COLORS
from .ui_components import show_error, show_success, create_button, center_window
# QuantityPromptDialog will be passed as a parameter or imported differently


class POSManager:
    """Manages Point of Sale operations."""
    
    def __init__(self, root, colors, bg_color, text_color):
        self.root = root
        self.colors = colors
        self.bg_color = bg_color
        self.text_color = text_color
        self.cart = []
        self.sell_item_tree = None
        self.cart_tree = None
        self.sell_item_var = None
        self.sell_qty_var = None
        
    def show_screen(self):
        """Display the POS/selling screen."""
        self._clear_window()
        
        self.sell_item_var = tk.StringVar()
        self.sell_qty_var = tk.StringVar()
        
        self.bg_color = "#2C2F33"
        self.text_color = "#FFFFFF"
        self.root.configure(bg=self.bg_color)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TEntry",
                       fieldbackground="#36393F",
                       foreground="#FFFFFF",
                       insertcolor="#FFFFFF",
                       borderwidth=2,
                       relief="solid")
        style.configure("Treeview",
                       background=self.bg_color,
                       foreground=self.text_color,
                       fieldbackground=self.bg_color)
        style.configure("Treeview.Heading",
                       background="#36393F",
                       foreground="#FFFFFF",
                       font=("Arial", 10, "bold"))

        content_frame = tk.Frame(self.root, bg=self.bg_color)
        content_frame.pack(fill="both", expand=True, padx=20, pady=20)

        left_frame = tk.Frame(content_frame, bg=self.bg_color)
        left_frame.pack(side="left", fill="both", expand=True)

        header_frame = tk.Frame(left_frame, bg=self.bg_color)
        header_frame.pack(fill="x", pady=(0, 5))
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_columnconfigure(1, weight=0)
        header_frame.grid_columnconfigure(2, weight=1)

        products_label = tk.Label(
            header_frame,
            text="Available Products",
            font=("Arial", 14, "bold"),
            bg=self.bg_color,
            fg=self.colors['secondary']
        )
        products_label.grid(row=0, column=1, sticky="n", pady=(0, 2))

        search_var = tk.StringVar()
        search_entry = ttk.Entry(
            header_frame,
            textvariable=search_var,
            width=20,
            font=("Arial", 10, "bold"),
            style="TEntry"
        )
        search_entry.grid(row=0, column=2, sticky="e", padx=(0, 10))

        def on_search_focus_in(event):
            if search_entry.get() == "Search items...":
                search_entry.delete(0, tk.END)
                search_entry.configure(foreground="#FFFFFF")
        def on_search_focus_out(event):
            if not search_entry.get():
                search_entry.insert(0, "Search items...")
                search_entry.configure(foreground="#888888")
        search_entry.insert(0, "Search items...")
        search_entry.configure(foreground="#888888")
        search_entry.bind("<FocusIn>", on_search_focus_in)
        search_entry.bind("<FocusOut>", on_search_focus_out)
        on_search_focus_out(None)

        tree_frame = tk.Frame(left_frame, bg=self.bg_color)
        tree_frame.pack(fill="both", expand=True, pady=(0, 10))

        self.sell_item_tree = ttk.Treeview(tree_frame,
                                         columns=("Name", "Quantity", "Price"),
                                         show="headings",
                                         height=15,
                                         style="Treeview")

        self.sell_item_tree.tag_configure("oddrow", background="#36393F")
        self.sell_item_tree.tag_configure("evenrow", background="#2C2F33")

        self.sell_item_tree.heading("Name", text="Product Name")
        self.sell_item_tree.heading("Quantity", text="Available")
        self.sell_item_tree.heading("Price", text="Price")

        self.sell_item_tree.column("Name", width=200, anchor="center")
        self.sell_item_tree.column("Quantity", width=100, anchor="center")
        self.sell_item_tree.column("Price", width=100, anchor="center")

        tree_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.sell_item_tree.yview)
        self.sell_item_tree.configure(yscrollcommand=tree_scrollbar.set)

        self.sell_item_tree.pack(side="left", fill="both", expand=True)
        tree_scrollbar.pack(side="right", fill="y")

        def update_treeview(*args):
            search_term = search_var.get().lower()
            if search_term == "search items...":
                search_term = ""

            for row in self.sell_item_tree.get_children():
                self.sell_item_tree.delete(row)
            items = search_inventory_items(search_term, include_category=False)
            for i, item in enumerate(items):
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.sell_item_tree.insert("", "end", values=item, tags=(tag,))

        search_var.trace_add("write", update_treeview)
        self.root.after_idle(update_treeview)
        self.sell_item_tree.update_idletasks()

        button_frame = tk.Frame(left_frame, bg=self.bg_color)
        button_frame.pack(fill="x", pady=10)

        center_frame = tk.Frame(button_frame, bg=self.bg_color)
        center_frame.pack(expand=True)

        # Store callbacks
        self.on_scan_barcode = None

        scan_btn = create_button(center_frame, "Scan Barcode", lambda: self.on_scan_barcode() if self.on_scan_barcode else None, self.colors['info'], width=15)
        scan_btn.pack(side="left", padx=5)

        add_cart_btn = create_button(center_frame, "Add to Cart", self.add_to_cart, self.colors['primary'], width=11)
        add_cart_btn.pack(side="left", padx=5)

        right_frame = tk.Frame(content_frame, bg=self.bg_color)
        right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))

        tk.Label(right_frame, text="Shopping Cart", font=("Arial", 14, "bold"),
                bg=self.bg_color, fg=self.colors['secondary']).pack(pady=(0, 5))

        cart_tree_frame = tk.Frame(right_frame, bg=self.bg_color)
        cart_tree_frame.pack(fill="both", expand=True, pady=(0, 10))

        self.cart_tree = ttk.Treeview(cart_tree_frame,
                                    columns=("Name", "Quantity", "Price", "Subtotal"),
                                    show="headings",
                                    height=15,
                                    style="Treeview")

        self.cart_tree.tag_configure("oddrow", background="#36393F")
        self.cart_tree.tag_configure("evenrow", background="#2C2F33")

        self.cart_tree.heading("Name", text="Product")
        self.cart_tree.heading("Quantity", text="Qty")
        self.cart_tree.heading("Price", text="Price")
        self.cart_tree.heading("Subtotal", text="Subtotal")

        self.cart_tree.column("Name", width=150, anchor="center")
        self.cart_tree.column("Quantity", width=80, anchor="center")
        self.cart_tree.column("Price", width=80, anchor="center")
        self.cart_tree.column("Subtotal", width=100, anchor="center")

        cart_scrollbar = ttk.Scrollbar(cart_tree_frame, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cart_scrollbar.set)

        self.cart_tree.pack(side="left", fill="both", expand=True, padx=(0, 5))
        cart_scrollbar.pack(side="left", fill="y")

        cart_button_frame = tk.Frame(right_frame, bg=self.bg_color)
        cart_button_frame.pack(fill="x", pady=10)

        checkout_btn = create_button(cart_button_frame, "Checkout", self.checkout, self.colors['success'], width=11)
        checkout_btn.pack(side="left", padx=5)

        remove_item_btn = create_button(cart_button_frame, "Remove Item", self.remove_cart_item, self.colors['warning'], width=11)
        remove_item_btn.pack(side="left", padx=5)

        total_frame = tk.Frame(right_frame, bg=self.bg_color)
        total_frame.pack(fill="x", pady=10)

        self.total_label = tk.Label(
            total_frame,
            text="Total: ₱0.00",
            font=("Arial", 16, "bold"),
            bg=self.bg_color,
            fg=self.colors['success']
        )
        self.total_label.pack()

        def on_item_select(event):
            selected = self.sell_item_tree.selection()
            if selected:
                item_values = self.sell_item_tree.item(selected[0], "values")
                self.sell_item_var.set(item_values[0])

        self.sell_item_tree.bind("<<TreeviewSelect>>", on_item_select)

        def on_item_double_click(event):
            selected = self.sell_item_tree.selection()
            if selected:
                item_values = self.sell_item_tree.item(selected[0], "values")
                item_name = item_values[0]
                stock_qty = int(item_values[1])
                price = float(item_values[2])

                dialog = QuantityPromptDialog(self.root, item_name, stock_qty, price)
                self.root.wait_window(dialog.dialog)

                if dialog.result is not None:
                    qty = dialog.result
                    result = get_item_quantity_and_price(item_name)
                    if result:
                        stock_qty, price = result
                        if stock_qty < qty:
                            messagebox.showerror("Stock Error", "Insufficient quantity available.")
                            return
                        for i, cart_item in enumerate(self.cart):
                            if cart_item[0].lower() == item_name.lower():
                                new_qty = cart_item[1] + qty
                                new_subtotal = new_qty * price
                                self.cart[i] = (item_name, new_qty, price, new_subtotal)
                                self.update_cart_tree()
                                return
                        subtotal = qty * price
                        self.cart.append((item_name, qty, price, subtotal))
                        self.update_cart_tree()

        self.sell_item_tree.bind("<Double-1>", on_item_double_click)

    def add_to_cart(self):
        """Add selected item to cart."""
        selected_item = self.sell_item_tree.selection()
        if not selected_item:
            show_error(self.root, "Please select an item first.")
            return

        item_values = self.sell_item_tree.item(selected_item[0], "values")
        item_name = item_values[0]
        stock_qty = int(item_values[1])
        price = float(item_values[2])

        dialog = QuantityPromptDialog(self.root, item_name, stock_qty, price)
        self.root.wait_window(dialog.dialog)

        if dialog.result is None:
            return

        qty = dialog.result
        result = get_item_quantity_and_price(item_name)
        if result:
            stock_qty, price = result
            if stock_qty < qty:
                messagebox.showerror("Stock Error", "Insufficient quantity available.")
                return
            for i, cart_item in enumerate(self.cart):
                if cart_item[0].lower() == item_name.lower():
                    new_qty = cart_item[1] + qty
                    new_subtotal = new_qty * price
                    self.cart[i] = (item_name, new_qty, price, new_subtotal)
                    self.update_cart_tree()
                    return
            subtotal = qty * price
            self.cart.append((item_name, qty, price, subtotal))
            self.update_cart_tree()

    def remove_cart_item(self):
        """Remove item from cart."""
        selected_item = self.cart_tree.selection()
        if not selected_item:
            show_error(self.root, "Please select an item to remove.")
            return
        item_values = self.cart_tree.item(selected_item[0], "values")
        item_name = item_values[0]

        self.cart = [item for item in self.cart if item[0] != item_name]
        self.update_cart_tree()

    def update_cart_tree(self):
        """Update the cart treeview display."""
        self.cart_tree.delete(*self.cart_tree.get_children())
        total = 0
        for i, item in enumerate(self.cart):
            name, qty, price, subtotal = item
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.cart_tree.insert("", "end", values=(name, qty, f"₱{price:.2f}", f"₱{subtotal:.2f}"), tags=(tag,))
            total += subtotal
        self.total_label.config(text=f"Total: ₱{total:.2f}")

    def checkout(self):
        """Process checkout and payment."""
        if not self.cart:
            messagebox.showwarning("Empty Cart", "Please add items to cart first.")
            return

        total = sum(item[3] for item in self.cart)

        payment_window = tk.Toplevel(self.root)
        payment_window.title("Payment")
        payment_window.geometry("400x300")
        payment_window.configure(bg=self.bg_color)
        payment_window.attributes('-topmost', True)
        center_window(payment_window)

        main_frame = tk.Frame(payment_window, bg=self.bg_color, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)

        tk.Label(main_frame, text="Payment", font=("Arial", 18, "bold"),
               bg=self.bg_color, fg="#00bfff").pack(pady=(0, 20))

        total_label = tk.Label(main_frame, text=f"Total: ₱{total:.2f}",
                              font=("Arial", 14, "bold"), bg=self.bg_color, fg=self.text_color)
        total_label.pack(pady=10)

        money_var = tk.StringVar()
        money_entry = ttk.Entry(main_frame, textvariable=money_var, width=30, font=("Arial", 12))
        money_entry.pack(pady=10)
        money_entry.focus_set()

        def process_payment():
            money_entered = money_var.get().strip()
            if not money_entered or not money_entered.replace('.', '', 1).isdigit():
                messagebox.showerror("Input Error", "Please enter a valid amount.")
                return

            money_entered = float(money_entered)
            if money_entered < total:
                messagebox.showerror("Insufficient Payment",
                                   f"Amount entered (₱{money_entered:.2f}) is less than total (₱{total:.2f})")
                return

            change = money_entered - total
            payment_window.destroy()
            self.process_sale(total, money_entered, change)

        button_frame = tk.Frame(main_frame, bg=self.bg_color)
        button_frame.pack(pady=20)

        process_btn = create_button(button_frame, "Process Payment", process_payment, self.colors['success'], width=15, height=2)
        process_btn.pack(pady=10)

        cancel_btn = create_button(button_frame, "Cancel", payment_window.destroy, self.colors['danger'], width=15)
        cancel_btn.pack()

        payment_window.bind("<Return>", lambda e: process_payment())
        payment_window.bind("<Escape>", lambda e: payment_window.destroy())

    def process_sale(self, total, money_entered, change):
        """Process the sale and update inventory."""
        try:
            with get_db_connection(INVENTORY_DB) as conn:
                cursor = conn.cursor()
                for item_name, item_data in self.cart.items() if isinstance(self.cart, dict) else enumerate(self.cart):
                    if isinstance(self.cart, list):
                        item_name = item_data[0]
                        qty = item_data[1]
                    else:
                        qty = item_data['quantity']
                    
                    cursor.execute('SELECT quantity FROM inventory WHERE name = ?', (item_name,))
                    result = cursor.fetchone()
                    if not result:
                        raise ValueError(f"Item {item_name} not found in inventory")

                    current_qty = result[0]
                    new_qty = current_qty - qty

                    if new_qty < 0:
                        raise ValueError(f"Insufficient stock for {item_name}")

                    cursor.execute('UPDATE inventory SET quantity = ? WHERE name = ?', (new_qty, item_name))

                conn.commit()

            # Add sale record
            items_str = "\n".join([f"{item[0]} x{item[1]} = ₱{item[3]:.2f}" for item in self.cart])
            add_sale(
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                items_str,
                total,
                money_entered,
                change
            )

            self.generate_receipt(total, money_entered, change)

            self.cart.clear()
            self.update_cart_tree()
            show_success(self.root, "Sale processed successfully!")

        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to process sale: {str(e)}")

    def generate_receipt(self, total, money_entered, change):
        """Generate and display receipt."""
        receipt_window = tk.Toplevel(self.root)
        receipt_window.title("Receipt")
        receipt_window.geometry("400x600")
        receipt_window.configure(bg="#FFFFFF")
        center_window(receipt_window)

        receipt_text = tk.Text(receipt_window, font=("Courier", 10), bg="#FFFFFF", fg="#000000")
        receipt_text.pack(fill="both", expand=True, padx=20, pady=20)

        receipt_content = f"""
{'='*40}
        PROJECT NEXUS
      INVENTORY & POS SYSTEM
{'='*40}
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*40}

Items:
"""
        for item in self.cart:
            name, qty, price, subtotal = item
            receipt_content += f"{name}\n"
            receipt_content += f"  {qty} x ₱{price:.2f} = ₱{subtotal:.2f}\n"

        receipt_content += f"""
{'='*40}
Total: ₱{total:.2f}
Cash: ₱{money_entered:.2f}
Change: ₱{change:.2f}
{'='*40}

Thank you for your purchase!
"""
        receipt_text.insert("1.0", receipt_content)
        receipt_text.config(state="disabled")

        tk.Button(receipt_window, text="Close", command=receipt_window.destroy,
                 bg=self.colors['danger'], fg="white", font=("Arial", 10, "bold")).pack(pady=10)

    def _clear_window(self):
        """Clear all widgets from the root window."""
        for widget in self.root.winfo_children():
            widget.destroy()

