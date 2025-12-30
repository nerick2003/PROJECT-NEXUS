"""
Project Nexus: Inventory & POS System
Main application file - refactored to use modular structure.
"""
import tkinter as tk
from tkinter import messagebox, ttk, simpledialog
import os
from datetime import datetime, timedelta
import time
import shutil
import subprocess
import customtkinter as ctk
import re
import sqlite3  # Still needed for some legacy methods

# Import cv2 for camera/image processing
try:
    import cv2
except ImportError:
    cv2 = None

# Import our modular components
from modules.config import (
    ADMIN_USERNAME, ADMIN_PASSWORD, STORE_LOCATION,
    INVENTORY_DB, SALES_DB, COLORS, BG_COLOR, TEXT_COLOR
)
from modules.database import (
    init_databases, edit_inventory_item, get_inventory_items,
    get_inventory_item, add_inventory_item, update_inventory_quantity,
    delete_inventory_item, add_sale, get_sales_data, get_db_connection,
    check_item_exists, get_item_quantity_and_price, search_inventory_items,
    get_all_inventory_for_display
)
from modules.barcode_scanner import decode, PYZBAR_AVAILABLE, get_pyzbar_error_message
from modules.ui_components import (
    show_error, show_warning, show_info, show_success,
    ask_question, ask_yes_no, create_button, center_window,
    CustomMessageBox
)
from modules.reports import export_sales_to_excel, export_sales_to_pdf, generate_daily_sales_excel
from modules.email_service import send_email_with_attachment, get_email_config

class QuantityPromptDialog:
    def __init__(self, parent, item_name, stock_qty, price):
        self.result = None
        self.stock_qty = stock_qty


        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add to Cart")
        self.dialog.geometry("400x450")
        self.dialog.configure(bg="#2C2F33")
        self.dialog.transient(parent)
        self.dialog.grab_set()


        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f'{width}x{height}+{x}+{y}')


        main_frame = tk.Frame(self.dialog, bg="#2C2F33", padx=25, pady=25)
        main_frame.pack(fill="both", expand=True)


        title_frame = tk.Frame(main_frame, bg="#2C2F33")
        title_frame.pack(pady=(0, 20))

        title_label = tk.Label(
            title_frame,
            text="Add to Cart",
            font=("Helvetica", 24, "bold"),
            fg="#00bfff",
            bg="#2C2F33"
        )
        title_label.pack()


        def update_title_color():
            current_color = title_label.cget("fg")
            if current_color == "#00bfff":
                title_label.configure(fg="#00e6ff")
            else:
                title_label.configure(fg="#00bfff")
            self.dialog.after(1000, update_title_color)

        update_title_color()


        details_frame = tk.Frame(main_frame, bg="#36393F", padx=20, pady=20)
        details_frame.pack(fill="x", pady=(0, 20))


        name_frame = tk.Frame(details_frame, bg="#36393F")
        name_frame.pack(fill="x", pady=5)
        tk.Label(name_frame,
                text="📦 Product:",
                font=("Arial", 12, "bold"),
                bg="#36393F",
                fg="#FFFFFF").pack(side="left")
        tk.Label(name_frame,
                text=item_name,
                font=("Arial", 12),
                bg="#36393F",
                fg="#FFFFFF").pack(side="right")


        price_frame = tk.Frame(details_frame, bg="#36393F")
        price_frame.pack(fill="x", pady=5)
        tk.Label(price_frame,
                text="💰 Price:",
                font=("Arial", 12, "bold"),
                bg="#36393F",
                fg="#FFFFFF").pack(side="left")
        tk.Label(price_frame,
                text=f"₱{price:.2f}",
                font=("Arial", 12),
                bg="#36393F",
                fg="#FFFFFF").pack(side="right")


        stock_frame = tk.Frame(details_frame, bg="#36393F")
        stock_frame.pack(fill="x", pady=5)
        tk.Label(stock_frame,
                text="📊 Available:",
                font=("Arial", 12, "bold"),
                bg="#36393F",
                fg="#FFFFFF").pack(side="left")
        tk.Label(stock_frame,
                text=str(stock_qty),
                font=("Arial", 12),
                bg="#36393F",
                fg="#FFFFFF").pack(side="right")


        qty_frame = tk.Frame(main_frame, bg="#2C2F33")
        qty_frame.pack(fill="x", pady=(0, 20))

        tk.Label(qty_frame,
                text="Enter Quantity:",
                font=("Arial", 12, "bold"),
                bg="#2C2F33",
                fg="#FFFFFF").pack(pady=(0, 10))


        input_frame = tk.Frame(qty_frame, bg="#2C2F33")
        input_frame.pack()

        self.qty_var = tk.StringVar(value="1")

        def update_qty(change):
            try:
                current = int(self.qty_var.get())
                new_qty = max(1, min(current + change, stock_qty))
                self.qty_var.set(str(new_qty))
            except ValueError:
                self.qty_var.set("1")


        minus_btn = tk.Button(input_frame,
                            text="-",
                            command=lambda: update_qty(-1),
                            bg="#36393F",
                            fg="#FFFFFF",
                            font=("Arial", 12, "bold"),
                            width=3,
                            relief="flat",
                            cursor="hand2")
        minus_btn.pack(side="left", padx=5)


        qty_entry = ttk.Entry(input_frame,
                            textvariable=self.qty_var,
                            width=8,
                            justify="center",
                            font=("Arial", 12))
        qty_entry.pack(side="left", padx=5)


        plus_btn = tk.Button(input_frame,
                           text="+",
                           command=lambda: update_qty(1),
                           bg="#36393F",
                           fg="#FFFFFF",
                           font=("Arial", 12, "bold"),
                           width=3,
                           relief="flat",
                           cursor="hand2")
        plus_btn.pack(side="left", padx=5)


        def on_enter(e):
            e.widget['background'] = '#4CAF50'

        def on_leave(e):
            e.widget['background'] = '#36393F'

        for btn in [minus_btn, plus_btn]:
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)


        button_frame = tk.Frame(main_frame, bg="#2C2F33")
        button_frame.pack(pady=20)


        confirm_btn = tk.Button(button_frame,
                              text="Add to Cart",
                              command=self.confirm,
                              bg="#4CAF50",
                              fg="white",
                              font=("Arial", 12, "bold"),
                              width=15,
                              height=2,
                              relief="flat",
                              cursor="hand2")
        confirm_btn.pack(side="left", padx=10)


        cancel_btn = tk.Button(button_frame,
                             text="Cancel",
                             command=self.cancel,
                             bg="#f44336",
                             fg="white",
                             font=("Arial", 12, "bold"),
                             width=10,
                             height=2,
                              relief="flat",
                              cursor="hand2")
        cancel_btn.pack(side="left", padx=10)


        def on_enter_main(e):
            if e.widget == confirm_btn:
                e.widget['background'] = '#45a049'
            else:
                e.widget['background'] = '#e53935'

        def on_leave_main(e):
            if e.widget == confirm_btn:
                e.widget['background'] = '#4CAF50'
            else:
                e.widget['background'] = '#f44336'

        confirm_btn.bind("<Enter>", on_enter_main)
        confirm_btn.bind("<Leave>", on_leave_main)
        cancel_btn.bind("<Enter>", on_enter_main)
        cancel_btn.bind("<Leave>", on_leave_main)


        self.dialog.bind("<Return>", lambda e: self.confirm())

        self.dialog.bind("<Escape>", lambda e: self.cancel())


        qty_entry.focus_set()

    def confirm(self):
        try:
            qty = int(self.qty_var.get())
            if 1 <= qty <= self.stock_qty:
                self.result = qty
                self.dialog.destroy()
            else:
                messagebox.showerror("Invalid Quantity",
                    f"Please enter a quantity between 1 and {self.stock_qty}")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number")

    def cancel(self):
        self.dialog.destroy()

class InventoryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Project Nexus: Inventory & POS System")
        self.root.geometry("800x600")
        self.root.minsize(600, 400)
        self.method = "manual"
        self.mode = None
        self.last_sale = None
        self.cart = []
        self.sell_item_var = tk.StringVar()


        self.bg_color = BG_COLOR
        self.text_color = TEXT_COLOR
        self.button_bg = "#4a90e2"
        self.colors = COLORS


        init_databases()

        self.show_login_screen()


    def show_login_screen(self):
        self.clear_window()
        self.root.geometry("400x500")
        self.root.attributes("-fullscreen", False)
        self.root.configure(bg="#1a1a1a")


        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TEntry",
                       fieldbackground="#2d2d2d",
                       foreground="#ffffff",
                       insertcolor="#ffffff",
                       borderwidth=2,
                       relief="solid")


        login_frame = tk.Frame(self.root, bg="#1a1a1a", padx=40, pady=40)
        login_frame.place(relx=0.5, rely=0.5, anchor="center")


        title_frame = tk.Frame(login_frame, bg="#1a1a1a")
        title_frame.pack(pady=(0, 30))


        title_label = tk.Label(
            title_frame,
            text="Project Nexus",
            font=("Helvetica", 28, "bold"),
            fg="#00bfff",
            bg="#1a1a1a"
        )
        title_label.pack()

        subtitle_label = tk.Label(
            title_frame,
            text="Inventory & POS System",
            font=("Helvetica", 12),
            fg="#808080",
            bg="#1a1a1a"
        )
        subtitle_label.pack(pady=(5, 0))


        login_box = tk.Frame(login_frame, bg="#2d2d2d", padx=30, pady=30)
        login_box.pack(fill="both", expand=True)


        username_frame = tk.Frame(login_box, bg="#2d2d2d")
        username_frame.pack(fill="x", pady=(0, 15))

        username_label = tk.Label(
            username_frame,
            text="Username",
            font=("Helvetica", 10, "bold"),
            fg="#00bfff",
            bg="#2d2d2d"
        )
        username_label.pack(anchor="w")

        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(
            username_frame,
            textvariable=self.username_var,
            width=30,
            font=("Helvetica", 11)
        )
        username_entry.pack(fill="x", pady=(5, 0))
        username_entry.focus_set()


        password_frame = tk.Frame(login_box, bg="#2d2d2d")
        password_frame.pack(fill="x", pady=(0, 20))

        password_label = tk.Label(
            password_frame,
            text="Password",
            font=("Helvetica", 10, "bold"),
            fg="#00bfff",
            bg="#2d2d2d"
        )
        password_label.pack(anchor="w")


        password_container = tk.Frame(password_frame, bg="#2d2d2d")
        password_container.pack(fill="x", pady=(5, 0))

        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(
            password_container,
            textvariable=self.password_var,
            show="•",
            width=30,
            font=("Helvetica", 11)
        )
        self.password_entry.pack(side="left", fill="x", expand=True)


        self.show_password = False
        def toggle_password():
            self.show_password = not self.show_password
            self.password_entry.configure(show="" if self.show_password else "•")
            show_btn.configure(text="Hide" if self.show_password else "Show")

        show_btn = tk.Button(
            password_container,
            text="Show",
            command=toggle_password,
            font=("Helvetica", 9),
            bg="#404040",
            fg="#ffffff",
            relief="flat",
            padx=10,
            cursor="hand2"
        )
        show_btn.pack(side="right", padx=(5, 0))


        login_btn = tk.Button(
            login_frame,
            text="Login",
            command=self.check_login,
            font=("Helvetica", 11, "bold"),
            bg="#00bfff",
            fg="white",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2"
        )
        login_btn.pack(pady=(20, 0))


        self.root.bind("<Return>", lambda e: self.check_login())


        def on_enter(e):
            login_btn.configure(bg="#0099cc")

        def on_leave(e):
            login_btn.configure(bg="#00bfff")

        login_btn.bind("<Enter>", on_enter)
        login_btn.bind("<Leave>", on_leave)

        close_btn = tk.Button(
            login_frame,
            text="Close",
            command=self.root.destroy,
            font=("Helvetica", 11, "bold"),
            bg="#f44336",
            fg="white",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2"
        )
        close_btn.pack(pady=(10, 0))
        close_btn.bind("<Enter>", lambda e: close_btn.configure(bg="#e53935"))
        close_btn.bind("<Leave>", lambda e: close_btn.configure(bg="#f44336"))



        self.error_label = tk.Label(
            login_frame,
            text="",
            fg="#ff4444",
            bg="#1a1a1a",
            font=("Helvetica", 10)
        )
        self.error_label.pack(pady=(10, 0))

    def check_login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        if not username or not password:
            self.error_label.configure(text="Please enter both username and password")
            return

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            self.error_label.configure(text="")
            self.ask_inventory_or_selling()
        else:
            self.error_label.configure(text="Invalid username or password")
            self.password_var.set("")
            self.password_entry.focus_set()

    def ask_inventory_or_selling(self):
        mode_window = tk.Toplevel(self.root)
        mode_window.title("Select Mode")
        mode_window.geometry("420x420")
        mode_window.configure(bg="#1a1a1a")
        mode_window.resizable(False, False)
        mode_window.grab_set()


        mode_window.update_idletasks()
        width = mode_window.winfo_width()
        height = mode_window.winfo_height()
        x = (mode_window.winfo_screenwidth() // 2) - (width // 2)
        y = (mode_window.winfo_screenheight() // 2) - (height // 2)
        mode_window.geometry(f'{width}x{height}+{x}+{y}')


        main_frame = tk.Frame(mode_window, bg="#1a1a1a", padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)


        title_frame = tk.Frame(main_frame, bg="#1a1a1a")
        title_frame.pack(pady=(0, 20))


        separator = ttk.Separator(title_frame, orient="horizontal")
        separator.pack(fill="x", pady=(0, 10))


        title_label = tk.Label(
            title_frame,
            text="Select Mode",
            font=("Helvetica", 22, "bold"),
            fg="#00bfff",
            bg="#1a1a1a"
        )
        title_label.pack()


        subtitle_label = tk.Label(
            title_frame,
            text="Choose your preferred mode",
            font=("Helvetica", 11),
            fg="#808080",
            bg="#1a1a1a"
        )
        subtitle_label.pack(pady=(5, 0))


        separator2 = ttk.Separator(title_frame, orient="horizontal")
        separator2.pack(fill="x", pady=(10, 0))


        mode_frame = tk.Frame(main_frame, bg="#2d2d2d", padx=10, pady=10)
        mode_frame.pack(fill="x", expand=False)
        mode_frame.pack_propagate(True)


        def create_mode_button(parent, text, description, command, color, hover_color):
            btn_frame = tk.Frame(parent, bg="#2d2d2d")
            btn_frame.pack(fill="x", pady=8)

            btn = tk.Button(
                btn_frame,
                text=text,
                command=command,
                font=("Helvetica", 12, "bold"),
                bg=color,
                fg="white",
                relief="flat",
                padx=5,
                pady=5,
                cursor="hand2"
            )
            btn.pack(fill="x")

            desc_label = tk.Label(
                btn_frame,
                text=description,
                font=("Helvetica", 10),
                fg="#cccccc",
                bg="#2d2d2d",
                wraplength=340,
                anchor="center",
                justify="center"
            )
            desc_label.pack(pady=(4, 0), fill="x")


            def on_enter(e):
                btn.configure(bg=hover_color)
                btn.configure(relief="sunken")

            def on_leave(e):
                btn.configure(bg=color)
                btn.configure(relief="flat")

            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)

            return btn


        inventory_btn = create_mode_button(
            mode_frame,
            "📦 Inventory Mode",
            "Manage your inventory, add/edit items, and track stock levels.",
            lambda: [mode_window.destroy(), self.set_mode("inventory")],
            self.colors['primary'],
            "#2ECC71"
        )

        selling_btn = create_mode_button(
            mode_frame,
            "💰 Selling Mode",
            "Process sales, manage transactions, and handle customer purchases.",
            lambda: [mode_window.destroy(), self.set_mode("selling")],
            self.colors['secondary'],
            "#FF6B6B"
        )


        def update_title_color():
            current_color = title_label.cget("fg")
            if current_color == "#00bfff":
                title_label.configure(fg="#00e6ff")
            else:
                title_label.configure(fg="#00bfff")
            mode_window.after(1000, update_title_color)

        update_title_color()


        mode_window.bind("<Escape>", lambda e: mode_window.destroy())

    def set_mode(self, mode, method="manual"):
        
        self.show_switch_message_and_transition(mode, method)

    def show_switch_message_and_transition(self, mode, method="manual"):
        message = f"Switching to {'Inventory' if mode == 'inventory' else 'Selling'}..."
        self.clear_window()
        msg_label = tk.Label(self.root, text=message, font=("Helvetica", 28, "bold"), fg="#3498DB", bg="#2C2F33")
        msg_label.place(relx=0.5, rely=0.45, anchor="center")
        loading_label = tk.Label(self.root, text="Loading", font=("Helvetica", 18), fg="#AAAAAA", bg="#2C2F33")
        loading_label.place(relx=0.5, rely=0.55, anchor="center")
        self.root.update()

        
        loading_states = ["Loading", "Loading.", "Loading..", "Loading..."]
        def animate_loading(step=0):
            loading_label.config(text=loading_states[step % len(loading_states)])
            if step < 3:  # 0,1,2,3 (4 frames, 200ms each = 800ms)
                self.root.after(200, lambda: animate_loading(step + 1))

        animate_loading()

        def do_switch():
            self.mode = mode
            self.method = method
            self.root.state("zoomed")
            if self.mode == "inventory":
                self.show_inventory_screen()
            elif self.mode == "selling":
                self.show_selling_screen()
        
        self.root.after(700, do_switch)


    def transition_to_mode(self, mode, method="manual"):
        
        message = f"Switching to {'Inventory' if mode == 'inventory' else 'Selling'}..."
        msg_label = tk.Label(self.root, text=message, font=("Helvetica", 28, "bold"), fg="#3498DB", bg="#2C2F33")
        msg_label.place(relx=0.5, rely=0.5, anchor="center")
        self.root.update()
        def start_fade():
            msg_label.destroy()
            
            overlay = tk.Toplevel(self.root)
            overlay.overrideredirect(True)
            overlay.geometry(f"{self.root.winfo_width()}x{self.root.winfo_height()}+{self.root.winfo_x()}+{self.root.winfo_y()}")
            overlay.lift()
            overlay.attributes("-topmost", True)
            overlay.configure(bg="#000000")
            try:
                overlay.attributes("-alpha", 0.0)
            except:
                pass  

            def fade_in(step=0):
                alpha = step / 10.0
                try:
                    overlay.attributes("-alpha", alpha)
                except:
                    pass
                if step < 10:
                    self.root.after(15, lambda: fade_in(step + 1))
                else:
                    
                    self.mode = mode
                    self.method = method
                    self.root.state("zoomed")
                    if self.mode == "inventory":
                        self.show_inventory_screen()
                    elif self.mode == "selling":
                        self.show_selling_screen()
                    self.root.after(10, lambda: fade_out(10))

            def fade_out(step):
                alpha = step / 10.0
                try:
                    overlay.attributes("-alpha", alpha)
                except:
                    pass
                if step > 0:
                    self.root.after(15, lambda: fade_out(step - 1))
                else:
                    overlay.destroy()

            fade_in()
        
        self.root.after(700, start_fade)



    def show_inventory_screen(self):

        self.bg_color = "#2C2F33"
        self.text_color = "#FFFFFF"
        self.button_bg = "#36393F"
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
                        background="#2C2F33",
                        fieldbackground="#2C2F33",
                        foreground="#FFFFFF",
                        font=("Arial", 11))
        style.configure("Treeview.Heading",
                       background="#36393F",
                       foreground="#FFFFFF",
                       font=("Arial", 10, "bold"))
        style.map("Treeview.Heading",
                 background=[("active", "#2196F3")],
                 foreground=[("active", "#FFFFFF")])
        style.map("Treeview",
                  background=[("selected", "#2ECC71")],
                  foreground=[("selected", "#FFFFFF")])

        self.clear_window()


        sidebar = tk.Frame(self.root, width=280, bg=self.bg_color)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)


        sidebar_content = tk.Frame(sidebar, bg=self.bg_color)
        sidebar_content.pack(expand=True, fill="both")


        container = tk.Frame(sidebar_content, bg=self.bg_color, padx=15, pady=0)
        container.pack(side="top", fill="both", expand=True)


        title_frame = tk.Frame(container, bg=self.bg_color)
        title_frame.pack(pady=(5, 5))

        title_label = tk.Label(
            title_frame,
            text="Project Nexus",
            font=("Helvetica", 24, "bold"),
            fg="#3498DB",
            bg=self.bg_color
        )
        title_label.pack()

        subtitle_label = tk.Label(
            title_frame,
            text="Inventory & POS System",
            font=("Helvetica", 11),
            fg="#2ECC71",
            bg=self.bg_color
        )
        subtitle_label.pack(pady=(5, 0))

        ttk.Separator(container, orient="horizontal").pack(fill="x", pady=10)

        actions_label = tk.Label(container,
                               text="Actions",
                               font=("Arial", 13, "bold"),
                               bg=self.bg_color,
                               fg=self.text_color)
        actions_label.pack(pady=(0, 10))

        sidebar_buttons_frame = tk.Frame(container, bg=self.bg_color)
        sidebar_buttons_frame.pack(fill="both", expand=True)

        button_width = 15
        button_height = 2
        button_padx = 10
        button_pady = 6
        button_border = 8
        font_size = 10

        def on_enter(e):

            if e.widget.original_color in [self.colors['primary'], self.colors['success']]:
                e.widget['background'] = self.colors['info']
                e.widget['activebackground'] = self.colors['info']
            else:
                e.widget['background'] = self.colors['primary']
                e.widget['activebackground'] = self.colors['primary']

        def on_leave(e):
            e.widget['background'] = e.widget.original_color
            e.widget['activebackground'] = e.widget.original_color

        # Use create_button from ui_components, but customize for sidebar layout
        def create_sidebar_button(parent, text, command, color, row):
            btn = create_button(parent, text, command, color, width=button_width, height=button_height)
            btn.original_color = color
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
            btn.pack(fill="x", expand=True, pady=2, padx=button_padx)
            return btn

        create_sidebar_button(sidebar_buttons_frame, "Scan Barcode", self.open_barcode_window, self.colors['info'], 0)
        create_sidebar_button(sidebar_buttons_frame, "Add Item", self.add_item, self.colors['primary'], 1)
        create_sidebar_button(sidebar_buttons_frame, "Edit Item", self.edit_item, self.colors['warning'], 2)
        create_sidebar_button(sidebar_buttons_frame, "Delete Item", self.delete_item, self.colors['danger'], 3)
        create_sidebar_button(sidebar_buttons_frame, "Sales Record", self.show_sales_record_menu, self.colors['secondary'], 4)
        create_sidebar_button(sidebar_buttons_frame, "Backup", self.backup_inventory, self.colors['info'], 5)
        create_sidebar_button(sidebar_buttons_frame, "Restore", self.restore_inventory, self.colors['warning'], 6)
        create_sidebar_button(sidebar_buttons_frame, "Email Report", self.email_daily_sales_report, self.colors['secondary'], 7)
        create_sidebar_button(sidebar_buttons_frame, "Generate Barcodes", self.generate_barcodes, self.colors['info'], 8)
        create_sidebar_button(sidebar_buttons_frame, "Switch to Selling", self.switch_mode, self.colors['primary'], 9)


        ttk.Separator(sidebar_buttons_frame, orient="horizontal").pack(fill="x", pady=15)


        logout_btn = tk.Button(sidebar_buttons_frame,
                             text="Logout",
                             command=self.logout,
                             bg=self.colors['danger'],
                             fg="white",
                             font=("Arial", 10, "bold"),
                             width=button_width,
                             height=button_height,
                             relief="flat",
                             cursor="hand2",
                             bd=0,
                             highlightthickness=0,
                             activebackground=self.colors['primary'])
        logout_btn.original_color = self.colors['danger']
        logout_btn.bind("<Enter>", on_enter)
        logout_btn.bind("<Leave>", on_leave)
        try:
            logout_btn.configure(borderwidth=0, highlightbackground=self.colors['danger'])
        except Exception:
            pass
        logout_btn.pack(fill="x", padx=button_padx, pady=button_pady)


        main_frame = tk.Frame(self.root, bg=self.bg_color)
        main_frame.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        main_frame.configure(bg=self.bg_color)


        inv_title_frame = tk.Frame(main_frame, bg=self.bg_color)
        inv_title_frame.pack(fill="x", pady=0)
        inv_title_frame.grid_columnconfigure(0, weight=1)
        inv_title_frame.grid_columnconfigure(1, weight=0)

        inv_label = tk.Label(
            inv_title_frame,
            text="Inventory List",
            font=("Arial", 14, "bold"),
            bg=self.bg_color,
            fg=self.colors['secondary']
        )
        inv_label.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(10, 0))


        inv_search_var = tk.StringVar()
        inv_search_entry = ttk.Entry(inv_title_frame,
                                     textvariable=inv_search_var,
                                     width=20,
                                     font=("Arial", 10, "bold"),
                                     style="TEntry")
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


        self.tree = ttk.Treeview(main_frame, columns=("Name", "Quantity", "Price", "Date Added", "Method"), show="headings")
        for col in ("Name", "Quantity", "Price", "Date Added", "Method"):
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center")
        self.tree.pack(fill="both", expand=True)


        self.tree.tag_configure("oddrow", background="#36393F")
        self.tree.tag_configure("evenrow", background="#2C2F33")


        self.tree.bind("<Double-1>", lambda event: self.edit_item())


        def update_inventory_treeview(*args):
            search_term = inv_search_var.get().lower()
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

        inv_search_var.trace_add("write", update_inventory_treeview)

        self.load_inventory()

    def add_item(self, prefill_name=None, method_used="manual"):
        """Add a new item to the inventory database."""
        add_window = tk.Toplevel(self.root)
        add_window.title("Add New Item")
        add_window.geometry("400x520")
        add_window.configure(bg="#2C2F33")
        add_window.resizable(False, False)
        add_window.attributes('-topmost', True)

        add_window.update_idletasks()
        width = add_window.winfo_width()
        height = add_window.winfo_height()
        x = (add_window.winfo_screenwidth() // 2) - (width // 2)
        y = (add_window.winfo_screenheight() // 2) - (height // 2)
        add_window.geometry(f'{width}x{height}+{x}+{y}')

        main_frame = tk.Frame(add_window, bg="#2C2F33", padx=30, pady=20)
        main_frame.pack(fill="both", expand=True)

        title_frame = tk.Frame(main_frame, bg="#2C2F33")
        title_frame.pack(pady=(0, 20))

        title_label = tk.Label(title_frame,
                             text="Add New Item",
                             font=("Arial", 20, "bold"),
                             bg="#2C2F33",
                             fg="#00bfff")
        title_label.pack()

        subtitle_label = tk.Label(title_frame,
                                text="Enter item details below",
                                font=("Arial", 10),
                                bg="#2C2F33",
                                fg="#808080")
        subtitle_label.pack(pady=(5, 0))

        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)

        form_frame = tk.Frame(main_frame, bg="#36393F", padx=20, pady=20)
        form_frame.pack(fill="x", pady=(0, 20))

        def create_input_field(parent, label_text, var):
            frame = tk.Frame(parent, bg="#36393F")
            frame.pack(fill="x", pady=8)

            label = tk.Label(frame,
                           text=label_text,
                           font=("Arial", 11, "bold"),
                           bg="#36393F",
                           fg="white")
            label.pack(anchor="w")

            entry = ttk.Entry(frame,
                            textvariable=var,
                            width=30,
                            font=("Arial", 11),
                            justify='center')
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

                # Check if item exists and get current quantity
                item_data = get_inventory_item(name)
                if item_data:
                    # Item exists, update quantity
                    current_qty = item_data[1]  # quantity is at index 1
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
                    # Item doesn't exist, add new item
                    if not add_inventory_item(name, qty, price, '', date_added, method_used):
                        return

                self.load_inventory()
                add_window.destroy()
                show_success(self.root, "Item added successfully!")

            except ValueError as e:
                messagebox.showerror("Input Error", f"Invalid input: {str(e)}")
            except sqlite3.Error as e:
                messagebox.showerror("Database Error", f"Failed to save item: {str(e)}")
            except Exception as e:
                messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")

        button_frame = tk.Frame(main_frame, bg="#2C2F33")
        button_frame.pack(fill="x", pady=(0, 10))

        def on_enter(e):
            if e.widget.original_color == self.colors['success']:
                e.widget['background'] = self.colors['info']
            else:
                e.widget['background'] = self.colors['primary']

        def on_leave(e):
            e.widget['background'] = e.widget.original_color

        save_btn = tk.Button(button_frame,
                           text="Save Item",
                           command=save_item,
                           bg=self.colors['success'],
                           fg="white",
                           font=("Arial", 12, "bold"),
                           width=20,
                           height=2,
                           relief="flat",
                           cursor="hand2")
        save_btn.original_color = self.colors['success']
        save_btn.bind("<Enter>", on_enter)
        save_btn.bind("<Leave>", on_leave)
        save_btn.pack(pady=10)

        cancel_btn = tk.Button(button_frame,
                             text="Cancel",
                             command=add_window.destroy,
                             bg=self.colors['danger'],
                             fg="white",
                             font=("Arial", 10, "bold"),
                             width=15,
                             relief="flat",
                             cursor="hand2")
        cancel_btn.original_color = self.colors['danger']
        cancel_btn.bind("<Enter>", on_enter)
        cancel_btn.bind("<Leave>", on_leave)
        cancel_btn.pack()

        add_window.bind("<Return>", lambda e: save_item())
        add_window.bind("<Escape>", lambda e: add_window.destroy())

        name_entry.focus_set()

    def edit_item(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showerror("Selection Error", "Please select an item to edit.")
            return

        item_values = self.tree.item(selected_item, "values")
        # Handle both 3-column (selling mode) and 5-column (inventory mode) treeviews
        if len(item_values) >= 5:
            item_name, item_qty, item_price, _, _ = item_values
        elif len(item_values) >= 3:
            item_name, item_qty, item_price = item_values[:3]
        else:
            messagebox.showerror("Selection Error", "Invalid item data format.")
            return

        edit_window = tk.Toplevel(self.root)
        edit_window.title("Edit Item")
        edit_window.geometry("420x370")
        edit_window.configure(bg=self.bg_color)
        edit_window.resizable(False, False)
        edit_window.attributes('-topmost', True)

        edit_window.update_idletasks()
        width = edit_window.winfo_width()
        height = edit_window.winfo_height()
        x = (edit_window.winfo_screenwidth() // 2) - (width // 2)
        y = (edit_window.winfo_screenheight() // 2) - (height // 2)
        edit_window.geometry(f'{width}x{height}+{x}+{y}')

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
            conn = sqlite3.connect(INVENTORY_DB)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE inventory
                SET name = ?, quantity = ?, price = ?
                WHERE name = ?
            ''', (new_name, new_qty, new_price, item_name))
            conn.commit()
            conn.close()
            self.load_inventory()
            edit_window.destroy()
            show_success(self.root, "Item updated successfully.")

        def cancel_edit():
            edit_window.destroy()


        button_frame = tk.Frame(main_frame, bg=self.bg_color)
        button_frame.pack(fill="x", pady=(10, 0))

        def on_enter(e):
            if e.widget.original_color in [self.colors['primary'], self.colors['success']]:
                e.widget['background'] = self.colors['info']
                e.widget['activebackground'] = self.colors['info']
            else:
                e.widget['background'] = self.colors['primary']
                e.widget['activebackground'] = self.colors['primary']

        def on_leave(e):
            e.widget['background'] = e.widget.original_color
            e.widget['activebackground'] = e.widget.original_color

        # Use create_button from ui_components module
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
            conn = sqlite3.connect(INVENTORY_DB)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM inventory WHERE name = ?', (item_name,))
            conn.commit()
            conn.close()

            show_success(self.root, f"Item '{item_name}' deleted successfully.")
            self.load_inventory()

    def load_inventory(self):
        """Load inventory items from the database."""
        try:
            items = get_all_inventory_for_display()

            if self.mode == "inventory":
                self.tree.delete(*self.tree.get_children())
                for i, item in enumerate(items):

                    item = list(item)
                    item[4] = item[4].upper()
                    tag = "evenrow" if i % 2 == 0 else "oddrow"
                    self.tree.insert("", "end", values=item, tags=(tag,))
            elif self.mode == "selling":
                self.sell_item_tree.delete(*self.sell_item_tree.get_children())
                for i, item in enumerate(items):
                    tag = "evenrow" if i % 2 == 0 else "oddrow"
                    self.sell_item_tree.insert("", "end", values=(item[0], item[1], item[2]), tags=(tag,))
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Failed to load inventory: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")


    def show_selling_screen(self):
        self.clear_window()


        self.sell_item_var = tk.StringVar()
        self.sell_qty_var = tk.StringVar()


        self.bg_color = "#2C2F33"
        self.text_color = "#FFFFFF"
        self.button_bg = "#36393F"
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
        style.map("Treeview.Heading",
                 background=[("active", "#2196F3")],
                 foreground=[("active", "#FFFFFF")])
        style.map("Treeview",
                 background=[("selected", "#2ECC71")],
                 foreground=[("selected", "#FFFFFF")])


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
            if os.path.exists(INVENTORY_DB):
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

        def on_enter(e):

            if e.widget.original_color in [self.colors['primary'], self.colors['success']]:
                e.widget['background'] = self.colors['info']
                e.widget['activebackground'] = self.colors['info']
            else:
                e.widget['background'] = self.colors['primary']
                e.widget['activebackground'] = self.colors['primary']

        def on_leave(e):
            e.widget['background'] = e.widget.original_color
            e.widget['activebackground'] = e.widget.original_color

        # Use create_button from ui_components module
        scan_btn = create_button(center_frame, "Scan Barcode", self.scan_barcode_selling, self.colors['info'], width=15)
        scan_btn.pack(side="left", padx=5)

        add_cart_btn = create_button(center_frame, "Add to Cart", self.add_to_cart, self.colors['primary'], width=11)
        add_cart_btn.pack(side="left", padx=5)


        right_frame = tk.Frame(content_frame, bg=self.bg_color)
        right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))


        tk.Label(right_frame,
                text="Shopping Cart",
                font=("Arial", 14, "bold"),
                bg=self.bg_color,
                fg=self.colors['secondary']).pack(pady=(0, 5))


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
        cart_scrollbar.pack(side="right", fill="y")


        cart_button_frame = tk.Frame(right_frame, bg=self.bg_color)
        cart_button_frame.pack(fill="x", pady=10)

        checkout_btn = create_button(cart_button_frame, "Checkout", self.checkout, self.colors['success'], width=11)
        checkout_btn.pack(side="left", padx=5)


        remove_item_btn = create_button(cart_button_frame, "Remove Item", self.remove_cart_item, self.colors['warning'], width=11)
        remove_item_btn.pack(side="left", padx=5)

        clear_cart_btn = create_button(cart_button_frame, "Clear Cart", self.clear_cart, self.colors['danger'], width=11)
        clear_cart_btn.pack(side="left", padx=5)


        logout_frame = tk.Frame(cart_button_frame, bg=self.bg_color)
        logout_frame.pack(side="right", padx=5)

        logout_btn = create_button(logout_frame, "Logout", self.logout, self.colors['danger'], width=11)
        logout_btn.pack(side="right")


        ttk.Separator(cart_button_frame, orient="vertical").pack(side="right", fill="y", padx=10)

        switch_btn = create_button(cart_button_frame, "Switch to Inventory", self.switch_mode, self.colors['primary'], width=18)
        switch_btn.pack(side="right", padx=5)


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

                    conn = sqlite3.connect(INVENTORY_DB)
                    cursor = conn.cursor()
                    cursor.execute('SELECT quantity, price FROM inventory WHERE name = ?', (item_name,))
                    result = cursor.fetchone()
                    conn.close()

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
                        return

        self.sell_item_tree.bind("<Double-1>", on_item_double_click)

    def auto_select_first_item_in_selling(self):

        children = self.sell_item_tree.get_children()
        if children:
            self.sell_item_tree.selection_set(children[0])
            self.sell_item_tree.focus(children[0])
            self.sell_item_tree.see(children[0])

            item_values = self.sell_item_tree.item(children[0], "values")
            if item_values:
                self.sell_item_var.set(item_values[0])

    def add_to_cart(self):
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
        if os.path.exists(INVENTORY_DB):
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
                return

        messagebox.showerror("Item Error", "Item not found in inventory.")

    def update_cart_tree(self):
        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)
        for i, item in enumerate(self.cart):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.cart_tree.insert("", "end", values=item, tags=(tag,))

    def clear_cart(self):
        """Clears all items from the cart."""
        self.cart = []
        self.update_cart_tree()
        show_info(self.root, "All items have been removed from the cart.")

    def checkout(self):
        """Process the checkout and save the sale to the database."""
        if not self.cart:
            show_warning(self.root, "Please add items to cart first.")
            return

        total = sum(item[3] for item in self.cart)

        def process_payment():
            try:
                entered_money = float(money_var.get())
                if entered_money < total:
                    show_error(self.root, "Insufficient money entered.")
                    payment_window.attributes('-topmost', True)
                    payment_window.lift()
                    payment_window.focus_force()
                    payment_window.after(100, lambda: payment_window.attributes('-topmost', False))
                    return
                change = entered_money - total


                RECEIPT_WIDTH = 40
                def center(text, width=RECEIPT_WIDTH-2):
                    return text.center(width)
                def border_line(char_left, char_mid, char_right):
                    return char_left + (char_mid * (RECEIPT_WIDTH-2)) + char_right
                def wrap_text(text, width):
                    import textwrap
                    return textwrap.wrap(text, width)
                def content_line(text):

                    return f"║{text.ljust(RECEIPT_WIDTH-2)}║"

                receipt = []

                receipt.append(border_line('╔','═','╗'))

                receipt.append(content_line(center('PROJECT NEXUS')))
                receipt.append(content_line(center('Inventory & POS System')))
                receipt.append(border_line('╠','═','╣'))

                for line in wrap_text(f'Store: {STORE_LOCATION}', RECEIPT_WIDTH-4):
                    receipt.append(content_line(' ' + line))

                receipt.append(content_line(' ' + f'Date: {datetime.now().strftime("%Y-%m-%d")}'))
                receipt.append(content_line(' ' + f'Time: {datetime.now().strftime("%H:%M:%S")}'))
                receipt.append(border_line('╠','═','╣'))

                receipt.append(content_line(' ITEM             QTY      PRICE'))
                receipt.append(border_line('╠','═','╣'))

                for item in self.cart:
                    name = item[0][:15]
                    qty = str(item[1])
                    price = f"₱{item[2]:.2f}"
                    line = f" {name:<15} {qty:>3}   {price:>10}"
                    receipt.append(content_line(line))
                receipt.append(border_line('╠','═','╣'))

                receipt.append(content_line(f' Total Amount:     {f"₱{total:,.2f}".rjust(17)}'))
                receipt.append(content_line(f' Money Received:   {f"₱{entered_money:,.2f}".rjust(17)}'))
                receipt.append(content_line(f' Change:           {f"₱{change:,.2f}".rjust(17)}'))
                receipt.append(border_line('╠','═','╣'))

                for line in wrap_text('Thank you for shopping! Please come again!', RECEIPT_WIDTH-4):
                    receipt.append(content_line(' ' + line.center(RECEIPT_WIDTH-4)))

                receipt.append(border_line('╚','═','╝'))
                receipt_text = '\n'.join(receipt)


                conn = sqlite3.connect(SALES_DB)
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO sales (date, items, total, money_entered, change)
                    VALUES (?, ?, ?, ?, ?)
                ''', (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                     receipt_text, total, entered_money, change))
                conn.commit()
                conn.close()

                conn = sqlite3.connect(INVENTORY_DB)
                cursor = conn.cursor()
                for item in self.cart:
                    cursor.execute('''
                        UPDATE inventory
                        SET quantity = quantity - ?
                        WHERE name = ?
                    ''', (item[1], item[0]))
                conn.commit()
                conn.close()


                receipt_window = tk.Toplevel(self.root)
                receipt_window.title("Receipt")
                receipt_window.geometry("400x600")
                receipt_window.configure(bg=self.bg_color)


                try:
                    if payment_window.winfo_exists():
                        payment_window.destroy()
                except Exception:
                    pass


                receipt_text_widget = tk.Text(
                    receipt_window,
                    wrap="none",
                    font=("Courier New", 10),
                    bg=self.bg_color,
                    fg=self.text_color,
                    padx=10,
                    pady=10
                )
                receipt_text_widget.pack(fill="both", expand=True)


                receipt_text_widget.insert("1.0", receipt_text)
                receipt_text_widget.config(state="disabled")


                print_btn = tk.Button(
                    receipt_window,
                    text="Print Receipt",
                    command=receipt_window.destroy,
                    bg=self.colors['primary'],
                    fg="white",
                    font=("Arial", 10, "bold")
                )
                print_btn.pack(pady=10)


                close_btn = tk.Button(
                    receipt_window,
                    text="Close",
                    command=receipt_window.destroy,
                    bg=self.colors['danger'],
                    fg="white",
                    font=("Arial", 10, "bold")
                )
                close_btn.pack(pady=5)

                self.cart = []
                self.update_cart_tree()
                self.load_inventory()

            except ValueError:
                messagebox.showerror("Input Error", "Please enter a valid amount.")


        payment_window = tk.Toplevel(self.root)
        payment_window.title("Payment")
        payment_window.geometry("400x500")
        payment_window.configure(bg=self.bg_color)
        payment_window.resizable(False, False)


        payment_window.update_idletasks()
        width = payment_window.winfo_width()
        height = payment_window.winfo_height()
        x = (payment_window.winfo_screenwidth() // 2) - (width // 2)
        y = (payment_window.winfo_screenheight() // 2) - (height // 2)
        payment_window.geometry(f'{width}x{height}+{x}+{y}')


        main_frame = tk.Frame(payment_window, bg=self.bg_color, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)


        title_label = tk.Label(main_frame,
                             text="Payment Details",
                             font=("Arial", 16, "bold"),
                             bg=self.bg_color,
                             fg=self.text_color)
        title_label.pack(pady=(0, 20))


        summary_frame = tk.Frame(main_frame, bg="#36393F", padx=15, pady=15)
        summary_frame.pack(fill="x", pady=(0, 20))


        tk.Label(summary_frame,
                text="Order Summary",
                font=("Arial", 12, "bold"),
                bg="#36393F",
                fg=self.text_color).pack(anchor="w", pady=(0, 10))


        for item in self.cart:
            item_frame = tk.Frame(summary_frame, bg="#36393F")
            item_frame.pack(fill="x", pady=2)


            tk.Label(item_frame,
                    text=f"{item[0]} x{item[1]}",
                    font=("Arial", 10),
                    bg="#36393F",
                    fg=self.text_color).pack(side="left")


            tk.Label(item_frame,
                    text=f"₱{item[3]:.2f}",
                    font=("Arial", 10),
                    bg="#36393F",
                    fg=self.text_color).pack(side="right")


        ttk.Separator(summary_frame, orient="horizontal").pack(fill="x", pady=10)


        total_frame = tk.Frame(summary_frame, bg="#36393F")
        total_frame.pack(fill="x")

        tk.Label(total_frame,
                text="Total Amount:",
                font=("Arial", 12, "bold"),
                bg="#36393F",
                fg=self.text_color).pack(side="left")

        tk.Label(total_frame,
                text=f"₱{total:.2f}",
                font=("Arial", 12, "bold"),
                bg="#36393F",
                fg="#4CAF50").pack(side="right")


        payment_frame = tk.Frame(main_frame, bg=self.bg_color)
        payment_frame.pack(fill="x", pady=(0, 20))


        tk.Label(payment_frame,
                text="Enter Amount:",
                font=("Arial", 12),
                bg=self.bg_color,
                fg=self.text_color).pack(anchor="center", pady=(0, 5))


        input_frame = tk.Frame(payment_frame, bg=self.bg_color)
        input_frame.pack(expand=True)


        entry_container = tk.Frame(input_frame, bg=self.bg_color)
        entry_container.pack(expand=True)

        tk.Label(entry_container,
                text="₱",
                font=("Arial", 14, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack(side="left", padx=(0, 5))

        money_var = tk.StringVar()
        money_entry = ttk.Entry(entry_container,
                              textvariable=money_var,
                              width=20,
                              font=("Arial", 12),
                              justify="center")
        money_entry.pack(side="left")
        money_entry.focus_set()


        button_frame = tk.Frame(main_frame, bg=self.bg_color)
        button_frame.pack(fill="x", pady=(0, 10))


        process_btn = tk.Button(button_frame,
                              text="Process Payment",
                              command=process_payment,
                              bg=self.colors['success'],
                              fg="white",
                              font=("Arial", 12, "bold"),
                              width=20,
                              height=2)
        process_btn.pack(pady=10)


        cancel_btn = tk.Button(button_frame,
                             text="Cancel",
                             command=payment_window.destroy,
                             bg=self.colors['danger'],
                             fg="white",
                             font=("Arial", 10, "bold"),
                             width=15)
        cancel_btn.pack()


        payment_window.bind("<Return>", lambda e: process_payment())

        payment_window.bind("<Escape>", lambda e: payment_window.destroy())

    def remove_cart_item(self):
        selected_item = self.cart_tree.selection()
        if not selected_item:
            show_error(self.root, "Please select an item to remove.")
            return
        item_values = self.cart_tree.item(selected_item[0], "values")
        item_name = item_values[0]

        self.cart = [item for item in self.cart if item[0] != item_name]
        self.update_cart_tree()


    def _scan_barcode(self, window, status_label, on_barcode_detected):
        """Generic barcode scanning method that can be used by both inventory and selling modes."""
        if not PYZBAR_AVAILABLE:
            error_msg = get_pyzbar_error_message()
            messagebox.showerror("Barcode Scanning Unavailable", error_msg)
            return
            
        try:
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                messagebox.showerror("Camera Error", "Could not open camera. Please check if your camera is connected and not in use by another application.")
                return

            status_label.config(text="Scanning...", fg="blue")
            window.update()

            while True:
                ret, frame = cap.read()
                if not ret:
                    status_label.config(text="Failed to capture frame", fg="red")
                    window.update()
                    break

                try:
                    barcodes = decode(frame)
                    for barcode in barcodes:
                        barcode_data = barcode.data.decode("utf-8")
                        status_label.config(text=f"Barcode detected: {barcode_data}", fg="green")
                        window.update()
                        time.sleep(0.5)
                        cap.release()
                        cv2.destroyAllWindows()
                        on_barcode_detected(barcode_data)
                        return

                    cv2.imshow("Scan Barcode - Press 'q' to cancel", frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        status_label.config(text="Scanning cancelled", fg="orange")
                        window.update()
                        break
                except ImportError as e:
                    # Handle the case where decode function raises ImportError
                    error_msg = str(e)
                    if "DLL" in error_msg or "libiconv" in error_msg or "libzbar" in error_msg:
                        messagebox.showerror("Barcode Scanning Error", error_msg)
                    else:
                        status_label.config(text=f"Error: {error_msg}", fg="red")
                        window.update()
                    break
                except ValueError as e:
                    # Handle unpacking errors specifically
                    error_msg = str(e)
                    if "not enough values to unpack" in error_msg or "too many values to unpack" in error_msg:
                        status_label.config(text=f"Error: Database format issue - {error_msg}", fg="red")
                    else:
                        status_label.config(text=f"Error: {error_msg}", fg="red")
                    window.update()
                    break
                except Exception as e:
                    status_label.config(text=f"Error: {str(e)}", fg="red")
                    window.update()
                    break

            cap.release()
            cv2.destroyAllWindows()
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")

    def open_barcode_window(self):
        """Opens a child window to scan a barcode and manipulate its quantity."""
        barcode_window = tk.Toplevel(self.root)
        barcode_window.title("Scan Barcode")
        barcode_window.geometry("400x300")
        barcode_window.configure(bg=self.bg_color)
        barcode_window.attributes('-topmost', True)


        camera_frame = tk.Frame(barcode_window, bg=self.bg_color)
        camera_frame.pack(pady=10)


        tk.Label(barcode_window,
                text="Position the barcode in front of the camera\nPress 'q' to cancel scanning",
                font=("Arial", 12),
                bg=self.bg_color,
                fg=self.text_color).pack(pady=10)


        status_label = tk.Label(barcode_window,
                              text="Ready to scan",
                              font=("Arial", 10),
                              bg=self.bg_color,
                              fg=self.text_color)
        status_label.pack(pady=5)

        def on_barcode_detected(barcode_data):
            barcode_window.destroy()
            self.add_item(prefill_name=barcode_data, method_used="barcode scan")


        button_frame = tk.Frame(barcode_window, bg=self.bg_color)
        button_frame.pack(pady=20)


        scan_button = self.create_button(button_frame,
                                       "Start Scanning",
                                       lambda: self._scan_barcode(barcode_window, status_label, on_barcode_detected),
                                       self.colors['primary'],
                                       width=15,
                                       height=2,
                                       font_size=12)
        scan_button.pack(pady=10)


        cancel_button = self.create_button(button_frame,
                                         "Cancel",
                                         barcode_window.destroy,
                                         self.colors['danger'],
                                         width=10)
        cancel_button.pack(pady=5)


        barcode_window.bind("<Escape>", lambda e: barcode_window.destroy())

    def scan_barcode_selling(self):
        """Scan barcode using the laptop camera and auto-select the item in the selling screen."""
        scan_window = tk.Toplevel(self.root)
        scan_window.title("Scan Barcode")
        scan_window.geometry("400x300")
        scan_window.configure(bg=self.bg_color)
        scan_window.attributes('-topmost', True)

        tk.Label(scan_window,
                text="Position the barcode in front of the camera\nPress 'q' to cancel scanning",
                font=("Arial", 12),
                bg=self.bg_color,
                fg=self.text_color).pack(pady=10)

        status_label = tk.Label(scan_window,
                              text="Ready to scan",
                              font=("Arial", 10),
                              bg=self.bg_color,
                              fg=self.text_color)
        status_label.pack(pady=5)

        def on_barcode_detected(barcode_data):
            try:
                item = get_inventory_item(barcode_data)

                if item is None:
                    status_label.config(text=f"No matching item found for barcode: {barcode_data}", fg="red")
                    scan_window.update()
                    return

                # get_inventory_item should always return exactly 4 values: (name, quantity, price, category)
                # Use index-based access to avoid unpacking errors
                try:
                    # Safely extract values using indices
                    if not isinstance(item, (tuple, list)) or len(item) < 3:
                        status_label.config(text=f"Invalid item data format: expected tuple/list with at least 3 values", fg="red")
                        scan_window.update()
                        return
                    
                    item_name = str(item[0]) if len(item) > 0 else ""
                    stock_qty = int(item[1]) if len(item) > 1 else 0
                    price = float(item[2]) if len(item) > 2 else 0.0
                    
                    if not item_name:
                        status_label.config(text=f"Invalid item name", fg="red")
                        scan_window.update()
                        return
                    
                    if stock_qty > 0:
                        scan_window.destroy()
                        dialog = QuantityPromptDialog(self.root, item_name, stock_qty, price)
                        self.root.wait_window(dialog.dialog)

                        if dialog.result is not None:
                            qty = dialog.result
                            subtotal = qty * price
                            self.cart.append((item_name, qty, price, subtotal))
                            self.update_cart_tree()
                    else:
                        status_label.config(text=f"Item '{item_name}' is out of stock", fg="red")
                        scan_window.update()
                        
                except (IndexError, ValueError, TypeError) as e:
                    status_label.config(text=f"Error processing item data: {str(e)}", fg="red")
                    scan_window.update()
                    
            except ValueError as e:
                error_msg = str(e)
                if "not enough values to unpack" in error_msg or "too many values to unpack" in error_msg:
                    status_label.config(text=f"Error: Database format issue - {error_msg}", fg="red")
                else:
                    status_label.config(text=f"Error: Invalid data format - {error_msg}", fg="red")
                scan_window.update()
            except Exception as e:
                status_label.config(text=f"Error: {str(e)}", fg="red")
                scan_window.update()

        button_frame = tk.Frame(scan_window, bg=self.bg_color)
        button_frame.pack(pady=20)

        scan_button = self.create_button(button_frame,
                                       "Start Scanning",
                                       lambda: self._scan_barcode(scan_window, status_label, on_barcode_detected),
                                       self.colors['primary'],
                                       width=15,
                                       height=2,
                                       font_size=12)
        scan_button.pack(pady=10)

        cancel_button = self.create_button(button_frame,
                                         "Cancel",
                                         scan_window.destroy,
                                         self.colors['danger'],
                                         width=10)
        cancel_button.pack(pady=5)

        scan_window.bind("<Escape>", lambda e: scan_window.destroy())

    def prompt_barcode_details(self, barcode_data, parent_window):
        """Prompts the user to enter quantity and price for a scanned barcode."""

        for widget in parent_window.winfo_children():
            widget.destroy()


        form_frame = tk.Frame(parent_window, bg=self.bg_color)
        form_frame.pack(pady=20, padx=20, fill="both", expand=True)


        tk.Label(form_frame,
                text="Add Item from Barcode",
                font=("Arial", 16, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack(pady=(0, 20))


        name_frame = tk.Frame(form_frame, bg=self.bg_color)
        name_frame.pack(fill="x", pady=5)
        tk.Label(name_frame,
                text="Item Name (from Barcode):",
                font=("Arial", 11, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack(anchor="w")
        name_label = tk.Label(name_frame,
                text=barcode_data,
                font=("Arial", 11),
                bg=self.bg_color,
                fg=self.text_color, anchor="w")
        name_label.pack(anchor="w", fill="x")


        qty_frame = tk.Frame(form_frame, bg=self.bg_color)
        qty_frame.pack(fill="x", pady=5)
        tk.Label(qty_frame,
                text="Quantity:",
                font=("Arial", 11, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack(anchor="w")
        qty_var = tk.StringVar()
        qty_entry = ttk.Entry(qty_frame, textvariable=qty_var, width=30, font=("Arial", 11))
        qty_entry.pack(fill="x", pady=5)


        price_frame = tk.Frame(form_frame, bg=self.bg_color)
        price_frame.pack(fill="x", pady=5)
        tk.Label(price_frame,
                text="Price (₱):",
                font=("Arial", 11, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack(anchor="w")
        price_var = tk.StringVar()
        price_entry = ttk.Entry(price_frame, textvariable=price_var, width=30, font=("Arial", 11))
        price_entry.pack(fill="x", pady=5)

        def save_details():
            qty = qty_var.get().strip()
            price = price_var.get().strip()

            if not qty.isdigit() or not price.replace('.', '', 1).isdigit():
                messagebox.showerror("Input Error", "Please enter valid quantity and price.")
                return

            self.qty_var.set(qty)
            self.price_var.set(price)
            self.update_inventory_with_barcode(barcode_data, qty, price)
            parent_window.destroy()


        button_frame = tk.Frame(form_frame, bg=self.bg_color)
        button_frame.pack(pady=20)


        save_button = tk.Button(button_frame,
                              text="Save Item",
                              command=save_details,
                              bg=self.colors['success'],
                              fg="white",
                              font=("Arial", 11, "bold"),
                              width=15)
        save_button.pack(side="left", padx=5)


        cancel_button = tk.Button(button_frame,
                                text="Cancel",
                                command=parent_window.destroy,
                                bg=self.colors['danger'],
                                fg="white",
                                font=("Arial", 11, "bold"),
                                width=10)
        cancel_button.pack(side="left", padx=5)


        qty_entry.focus_set()


        parent_window.bind("<Return>", lambda e: save_details())

        parent_window.bind("<Escape>", lambda e: parent_window.destroy())

    def update_inventory_with_barcode(self, barcode_data, qty, price):
        """Updates the inventory with the scanned barcode details."""
        date_added = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        method_used = "barcode scan"

        conn = sqlite3.connect(INVENTORY_DB)
        cursor = conn.cursor()

        cursor.execute('SELECT quantity FROM inventory WHERE name = ?', (barcode_data,))
        existing_item = cursor.fetchone()

        if existing_item:
            new_qty = existing_item[0] + int(qty)
            cursor.execute('''
                UPDATE inventory
                SET quantity = ?, price = ?, date_added = ?, method = ?
                WHERE name = ?
            ''', (new_qty, price, date_added, method_used, barcode_data))
        else:

            cursor.execute('''
                INSERT INTO inventory (name, quantity, price, date_added, method)
                VALUES (?, ?, ?, ?, ?)
            ''', (barcode_data, qty, price, date_added, method_used))

        conn.commit()
        conn.close()

        self.load_inventory()
        messagebox.showinfo("Success", f"Item '{barcode_data}' added with quantity {qty} and price {price}.")

    def switch_mode(self):
        """Switches between inventory and selling modes."""
        if self.mode == "inventory":
            self.set_mode("selling")
        else:
            self.set_mode("inventory")

    def logout(self):
        """Logs out the current user and returns to the login screen."""
        result = ask_yes_no(self.root, "Are you sure you want to logout?")
        if result == "yes":
            self.clear_window()
            self.root.state("normal")
            self.root.geometry("400x500")
            self.show_login_screen()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_sales_record_menu(self):
        menu = tk.Toplevel(self.root)
        menu.title("Sales Records")
        menu.geometry("400x500")
        menu.configure(bg=self.bg_color)
        menu.resizable(False, False)

        menu.update_idletasks()
        width = menu.winfo_width()
        height = menu.winfo_height()
        x = (menu.winfo_screenwidth() // 2) - (width // 2)
        y = (menu.winfo_screenheight() // 2) - (height // 2)
        menu.geometry(f'{width}x{height}+{x}+{y}')

        title_frame = tk.Frame(menu, bg=self.bg_color)
        title_frame.pack(pady=20)

        tk.Label(title_frame,
                text="Sales Records",
                font=("Arial", 16, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack()

        date_frame = tk.Frame(menu, bg=self.bg_color)
        date_frame.pack(pady=10)

        tk.Label(date_frame,
                text="Select Date Range:",
                font=("Arial", 12, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack(pady=(0, 10))

        quick_select_frame = tk.Frame(menu, bg=self.bg_color)
        quick_select_frame.pack(pady=5)

        button_width = 18
        button_height = 2
        button_padx = 8
        button_pady = 6

        def on_enter(e):
            if e.widget.original_color in [self.colors['primary'], self.colors['success']]:
                e.widget['background'] = self.colors['info']
                e.widget['activebackground'] = self.colors['info']
            else:
                e.widget['background'] = self.colors['primary']
                e.widget['activebackground'] = self.colors['primary']

        def on_leave(e):
            e.widget['background'] = e.widget.original_color
            e.widget['activebackground'] = e.widget.original_color

        def create_button(parent, text, command, color):
            btn = tk.Button(parent,
                          text=text,
                          command=command,
                          bg=color,
                          fg="white",
                          font=("Arial", 11, "bold"),
                          width=button_width,
                          height=button_height,
                          relief="flat",
                          cursor="hand2",
                          bd=0,
                          highlightthickness=0,
                          activebackground=color)
            btn.original_color = color
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
            try:
                btn.configure(borderwidth=0, highlightbackground=color)
            except Exception:
                pass
            btn.pack(pady=button_pady, padx=button_padx, fill="x")
            return btn

        create_button(quick_select_frame, "Today's Sales", lambda: self.show_sales_data(1), self.colors['primary'])
        create_button(quick_select_frame, "Last 7 Days", lambda: self.show_sales_data(7), self.colors['primary'])
        create_button(quick_select_frame, "Last 15 Days", lambda: self.show_sales_data(15), self.colors['primary'])
        create_button(quick_select_frame, "Last 30 Days", lambda: self.show_sales_data(30), self.colors['primary'])

        export_frame = tk.Frame(menu, bg=self.bg_color)
        export_frame.pack(pady=20)

        tk.Label(export_frame,
                text="Export Options:",
                font=("Arial", 12, "bold"),
                bg=self.bg_color,
                fg=self.text_color).pack(pady=(0, 10))

        def export_to_excel():
            self.export_sales_to_excel()

        def export_to_pdf():
            self.export_sales_to_pdf()

        create_button(export_frame, "Export to Excel", export_to_excel, self.colors['success'])
        create_button(export_frame, "Export to PDF", export_to_pdf, self.colors['warning'])

    def _create_sales_window(self, title):
        """Helper method to create a sales window with common layout."""
        sales_window = tk.Toplevel(self.root)
        sales_window.title(title)
        sales_window.geometry("800x600")
        sales_window.configure(bg=self.bg_color)


        try:
            sales_window.state("zoomed")
        except Exception:
            sales_window.attributes("-zoomed", True)


        main_frame = tk.Frame(sales_window, bg=self.bg_color)
        main_frame.pack(fill="both", expand=True)


        title_label = tk.Label(main_frame,
                             text=title,
                             font=("Arial", 16, "bold"),
                             bg=self.bg_color,
                             fg=self.text_color)
        title_label.pack(pady=(0, 20))

        return sales_window, main_frame

    def _create_sales_treeview(self, parent_frame):
        """Helper method to create a treeview for sales data."""
        tree_frame = tk.Frame(parent_frame, bg=self.bg_color)
        tree_frame.pack(fill="both", expand=True)

        columns = ("Date", "Items", "Total", "Money Received", "Change")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=20)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=150, anchor="center")
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        return tree

    def _create_summary_display(self, parent_frame, total_sales, total_transactions, avg_sale):
        """Helper method to create summary display for sales data."""
        footer_frame = tk.Frame(parent_frame, bg=self.bg_color)
        footer_frame.pack(side="bottom", fill="x", pady=30)

        center_inner = tk.Frame(footer_frame, bg=self.bg_color)
        center_inner.pack(anchor="center")

        summary_data = [
            ("Total Sales:", f"₱{total_sales:.2f}"),
            ("Total Transactions:", str(total_transactions)),
            ("Average Sale:", f"₱{avg_sale:.2f}")
        ]

        for label, value in summary_data:
            frame = tk.Frame(center_inner, bg=self.bg_color)
            frame.pack(anchor="center")
            tk.Label(frame,
                    text=label,
                    font=("Arial", 12, "bold"),
                    bg=self.bg_color,
                    fg=self.text_color).pack(side="left")
            tk.Label(frame,
                    text=value,
                    font=("Arial", 12),
                    bg=self.bg_color,
                    fg=self.text_color).pack(side="left")

        return center_inner

    def _process_sales_data(self, sales):
        """Helper method to process sales data and calculate summary."""
        total_sales = sum(sale[2] for sale in sales)
        total_transactions = len(sales)
        avg_sale = total_sales / total_transactions if total_transactions > 0 else 0
        return total_sales, total_transactions, avg_sale

    def _get_items_summary(self, items):
        """Helper method to extract summary from items string."""
        items_summary = "See details..."
        lines = items.split('\n') if items else []
        found_header = False
        for line in lines:
            if 'ITEM' in line:
                found_header = True
                continue
            if found_header and line.strip() and not any(c in line for c in '═╔╚╠║'):
                items_summary = line.strip()
                break
        return items_summary

    def show_sales_data(self, days):
        """Display sales data from the database for the specified number of days."""
        title = f"Sales Report - Last {days} Day(s)"
        sales_window, main_frame = self._create_sales_window(title)
        tree = self._create_sales_treeview(main_frame)

        conn = sqlite3.connect(SALES_DB)
        cursor = conn.cursor()
        start_date = datetime.now() - timedelta(days=days)
        cursor.execute('''
            SELECT date, items, total, money_entered, change
            FROM sales
            WHERE datetime(date) >= datetime(?)
            ORDER BY date DESC
        ''', (start_date.strftime("%Y-%m-%d %H:%M:%S"),))

        sales = cursor.fetchall()
        conn.close()


        total_sales, total_transactions, avg_sale = self._process_sales_data(sales)


        for sale in sales:
            date, items, total, money_entered, change = sale
            items_summary = self._get_items_summary(items)
            tree.insert("", "end", values=(
                date,
                items_summary,
                f"₱{total:.2f}",
                f"₱{money_entered:.2f}",
                f"₱{change:.2f}"
            ))


        center_inner = self._create_summary_display(main_frame, total_sales, total_transactions, avg_sale)


        tk.Button(center_inner,
                 text="Close",
                 command=sales_window.destroy,
                 bg=self.colors['danger'],
                 fg="white",
                 font=("Arial", 10, "bold"),
                 width=20).pack(pady=10)


        def on_row_double_click(event):
            selected = tree.selection()
            if selected:
                item = tree.item(selected[0])
                values = item['values']

                for sale in sales:
                    if sale[0] == values[0]:
                        receipt_text = sale[1]
                        break
                else:
                    receipt_text = "Receipt not found."

                receipt_window = tk.Toplevel(sales_window)
                receipt_window.title("Full Receipt")
                receipt_window.geometry("420x520")
                receipt_window.configure(bg=self.bg_color)
                text_widget = tk.Text(receipt_window, wrap="none", font=("Courier New", 10), bg=self.bg_color, fg=self.text_color)
                text_widget.pack(fill="both", expand=True, padx=10, pady=10)
                text_widget.insert("1.0", receipt_text)
                text_widget.config(state="disabled")
                tk.Button(receipt_window, text="Close", command=receipt_window.destroy, bg=self.colors['danger'], fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        tree.bind("<Double-1>", on_row_double_click)

    def show_sales_data_custom(self, start_date, end_date):
        """Display sales data for a custom date range."""
        title = f"Sales Report - {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        sales_window, main_frame = self._create_sales_window(title)
        tree = self._create_sales_treeview(main_frame)

        conn = sqlite3.connect(SALES_DB)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT date, items, total, money_entered, change
            FROM sales
            WHERE datetime(date) BETWEEN datetime(?) AND datetime(?)
            ORDER BY date DESC
        ''', (start_date.strftime("%Y-%m-%d %H:%M:%S"),
              end_date.strftime("%Y-%m-%d %H:%M:%S")))

        sales = cursor.fetchall()
        conn.close()


        total_sales, total_transactions, avg_sale = self._process_sales_data(sales)


        for sale in sales:
            date, items, total, money_entered, change = sale
            items_summary = self._get_items_summary(items)
            tree.insert("", "end", values=(
                date,
                items_summary,
                f"₱{total:.2f}",
                f"₱{money_entered:.2f}",
                f"₱{change:.2f}"
            ))


        center_inner = self._create_summary_display(main_frame, total_sales, total_transactions, avg_sale)


        tk.Button(center_inner,
                 text="Close",
                 command=sales_window.destroy,
                 bg=self.colors['danger'],
                 fg="white",
                 font=("Arial", 10, "bold"),
                 width=20).pack(pady=10)


        def on_row_double_click(event):
            selected = tree.selection()
            if selected:
                item = tree.item(selected[0])
                values = item['values']

                for sale in sales:
                    if sale[0] == values[0]:
                        receipt_text = sale[1]
                        break
                else:
                    receipt_text = "Receipt not found."

                receipt_window = tk.Toplevel(sales_window)
                receipt_window.title("Full Receipt")
                receipt_window.geometry("420x520")
                receipt_window.configure(bg=self.bg_color)
                text_widget = tk.Text(receipt_window, wrap="none", font=("Courier New", 10), bg=self.bg_color, fg=self.text_color)
                text_widget.pack(fill="both", expand=True, padx=10, pady=10)
                text_widget.insert("1.0", receipt_text)
                text_widget.config(state="disabled")
                tk.Button(receipt_window, text="Close", command=receipt_window.destroy, bg=self.colors['danger'], fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        tree.bind("<Double-1>", on_row_double_click)

    def _prepare_sales_data_for_export(self, sales):
        """Helper method to prepare sales data for export."""
        data = []
        total_sales = 0
        for sale in sales:
            date, items, total, money_entered, change = sale
            cleaned_items = '\n'.join([
                re.sub(r'[║╔╗╚╝╠╣═]+', '', line).strip() for line in items.split('\n')
                if line.strip() and not re.match(r'^[╔╗╚╝╠╣═]+$', line.strip())
            ])
            data.append({
                'date': date,
                'items': cleaned_items,
                'total': total,
                'money_entered': money_entered,
                'change': change
            })
            total_sales += total
        return data, total_sales

    def _get_all_sales_data(self):
        """Helper method to get all sales data from database."""
        conn = sqlite3.connect(SALES_DB)
        cursor = conn.cursor()
        cursor.execute('SELECT date, items, total, money_entered, change FROM sales ORDER BY date DESC')
        sales = cursor.fetchall()
        conn.close()
        return sales

    def export_sales_to_excel(self):
        """Export sales data to Excel file using the reports module."""
        export_sales_to_excel(parent=self.root)

    def export_sales_to_pdf(self):
        """Export sales data to PDF file using the reports module."""
        export_sales_to_pdf(parent=self.root)

    def email_daily_sales_report(self):
        """Email daily sales report using the email service module."""
        try:
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            
            # Generate daily sales Excel report
            excel_file = generate_daily_sales_excel(today, self.root)
            if not excel_file:
                return
            
            # Get email config
            sender_email, _, recipient_email = get_email_config()
            
            # Calculate total sales for email body
            from datetime import timedelta
            cutoff_date = today.strftime("%Y-%m-%d %H:%M:%S")
            sales = get_sales_data()
            today_sales = [sale for sale in sales if sale[0] >= cutoff_date]
            total_sales = sum(sale[2] for sale in today_sales)
            
            # Prepare email
            subject = f"Daily Sales Report - {today.strftime('%Y-%m-%d')}"
            body = f"Please find attached the daily sales report for {today.strftime('%Y-%m-%d')}.\n\n"
            body += f"Total Sales: ₱{total_sales:.2f}\n"
            body += f"Number of Transactions: {len(today_sales)}\n\n"
            body += "Thank you for using Project Nexus!"
            
            # Send email
            if send_email_with_attachment(recipient_email, subject, body, excel_file, self.root):
                # Clean up temporary file
                try:
                    os.remove(excel_file)
                except:
                    pass
                    
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")

    def backup_inventory(self):
        """Creates a backup of the inventory file."""
        if os.path.exists(INVENTORY_DB):
            backup_file = os.path.join(os.path.dirname(INVENTORY_DB), f"{os.path.basename(INVENTORY_DB)}.backup")
            shutil.copy2(INVENTORY_DB, backup_file)
            show_success(self.root, "Inventory backup created successfully!")
        else:
            show_error(self.root, "Inventory database not found!")

    def restore_inventory(self):
        """Restores the inventory file from a backup."""
        backup_file = os.path.join(os.path.dirname(INVENTORY_DB), f"{os.path.basename(INVENTORY_DB)}.backup")
        if os.path.exists(backup_file):
            confirm = ask_yes_no(self.root, "Are you sure you want to restore from backup? This will overwrite current inventory.")
            if confirm != "yes":
                return
            shutil.copy2(backup_file, INVENTORY_DB)
            show_success(self.root, "Inventory restored successfully!")
            self.load_inventory()
        else:
            show_error(self.root, "No backup file found!")

    def generate_barcodes(self):
        """Generates barcodes for all items in the inventory and saves them as PNG files."""
        from barcode import Code128
        from barcode.writer import ImageWriter


        confirm = ask_yes_no(self.root, "Are you sure you want to generate barcodes for all items?")
        if confirm != "yes":
            return

        if not os.path.exists("FOR SALE"):
            os.makedirs("FOR SALE")

        conn = sqlite3.connect(INVENTORY_DB)
        cursor = conn.cursor()
        cursor.execute('SELECT name, quantity, price, date_added, method FROM inventory')
        items = cursor.fetchall()
        conn.close()

        for item in items:
            name, qty, price, date, method = item
            barcode_file = os.path.join("FOR SALE", f"{name}.png")


            try:
                if not os.path.exists(barcode_file):
                    barcode = Code128(name, writer=ImageWriter())
                    barcode.save(barcode_file.replace(".png", ""))
            except Exception as e:
                show_error(self.root, f"Failed to generate barcode for {name}: {str(e)}")
                continue

        show_success(self.root, "Barcodes generated and saved in the 'FOR SALE' folder.")

    def process_sale(self):
        """Process the sale and generate receipt."""
        try:
            if not self.cart:
                messagebox.showwarning("Empty Cart", "Please add items to cart first.")
                return

            total = sum(item['price'] * item['quantity'] for item in self.cart.values())

            money_entered = self.money_var.get().strip()
            if not money_entered or not money_entered.replace('.', '', 1).isdigit():
                messagebox.showerror("Input Error", "Please enter a valid amount.")
                return

            money_entered = float(money_entered)
            if money_entered < total:
                messagebox.showerror("Insufficient Payment",
                                   f"Amount entered (₱{money_entered:.2f}) is less than total (₱{total:.2f})")
                return

            change = money_entered - total

            try:
                with get_db_connection(INVENTORY_DB) as conn:
                    cursor = conn.cursor()
                    for item_name, item_data in self.cart.items():
                        cursor.execute('SELECT quantity FROM inventory WHERE name = ?', (item_name,))
                        result = cursor.fetchone()
                        if not result:
                            raise ValueError(f"Item {item_name} not found in inventory")

                        current_qty = result[0]
                        new_qty = current_qty - item_data['quantity']

                        if new_qty < 0:
                            raise ValueError(f"Insufficient stock for {item_name}")

                        cursor.execute('''
                            UPDATE inventory
                            SET quantity = ?
                            WHERE name = ?
                        ''', (new_qty, item_name))

                    conn.commit()


                with get_db_connection(SALES_DB) as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO sales (date, items, total, money_entered, change)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        str(self.cart),
                        total,
                        money_entered,
                        change
                    ))
                    conn.commit()

                self.generate_receipt(total, money_entered, change)

                self.cart.clear()
                self.update_cart_display()
                self.money_var.set("")
                self.load_inventory()

                messagebox.showinfo("Success", "Sale processed successfully!")

            except ValueError as e:
                messagebox.showerror("Error", str(e))
                return
            except sqlite3.Error as e:
                messagebox.showerror("Database Error", f"Failed to process sale: {str(e)}")
                return

        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")

    def generate_receipt(self, total, money_entered, change):
        """Generate a receipt for the sale."""
        try:

            receipt_window = tk.Toplevel(self.root)
            receipt_window.title("Receipt")
            receipt_window.geometry("400x600")
            receipt_window.configure(bg="white")
            receipt_window.resizable(False, False)


            receipt_window.update_idletasks()
            width = receipt_window.winfo_width()
            height = receipt_window.winfo_height()
            x = (receipt_window.winfo_screenwidth() // 2) - (width // 2)
            y = (receipt_window.winfo_screenheight() // 2) - (height // 2)
            receipt_window.geometry(f'{width}x{height}+{x}+{y}')


            receipt_frame = tk.Frame(receipt_window, bg="white", padx=20, pady=20)
            receipt_frame.pack(fill="both", expand=True)


            tk.Label(receipt_frame,
                    text="PROJECT NEXUS",
                    font=("Arial", 16, "bold"),
                    bg="white").pack(pady=(0, 5))
            tk.Label(receipt_frame,
                    text=STORE_LOCATION,
                    font=("Arial", 10),
                    bg="white").pack()
            tk.Label(receipt_frame,
                    text=f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    font=("Arial", 10),
                    bg="white").pack(pady=(0, 20))


            tk.Label(receipt_frame,
                    text="Items:",
                    font=("Arial", 12, "bold"),
                    bg="white").pack(anchor="w")

            for item_name, item_data in self.cart.items():
                item_text = f"{item_name} x{item_data['quantity']} = ₱{item_data['price'] * item_data['quantity']:.2f}"
                tk.Label(receipt_frame,
                        text=item_text,
                        font=("Arial", 10),
                        bg="white").pack(anchor="w")


            tk.Label(receipt_frame,
                    text="-" * 40,
                    bg="white").pack(pady=10)

            total_text = f"Total: ₱{total:.2f}"
            tk.Label(receipt_frame,
                    text=total_text,
                    font=("Arial", 12, "bold"),
                    bg="white").pack(anchor="w")

            money_text = f"Money Entered: ₱{money_entered:.2f}"
            tk.Label(receipt_frame,
                    text=money_text,
                    font=("Arial", 10),
                    bg="white").pack(anchor="w")

            change_text = f"Change: ₱{change:.2f}"
            tk.Label(receipt_frame,
                    text=change_text,
                    font=("Arial", 10),
                    bg="white").pack(anchor="w")


            tk.Label(receipt_frame,
                    text="Thank you for your purchase!",
                    font=("Arial", 10, "italic"),
                    bg="white").pack(pady=20)


            print_btn = tk.Button(receipt_frame,
                                text="Print Receipt",
                                command=lambda: self.print_receipt(receipt_frame),
                                bg=self.colors['success'],
                                fg="white",
                                font=("Arial", 10, "bold"))
            print_btn.pack(pady=10)


            close_btn = tk.Button(receipt_frame,
                                text="Close",
                                command=receipt_window.destroy,
                                bg=self.colors['danger'],
                                fg="white",
                                font=("Arial", 10, "bold"))
            close_btn.pack()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate receipt: {str(e)}")

    def create_button(self, parent, text, command, color, width=11, height=2, font_size=10, font_weight="bold"):
        """Creates a styled button with hover effects."""
        btn = tk.Button(parent,
                       text=text,
                       command=command,
                       bg=color,
                       fg="white",
                       font=("Arial", font_size, font_weight),
                       width=width,
                       height=height,
                       relief="flat",
                       cursor="hand2",
                       bd=0,
                       highlightthickness=0,
                       activebackground=color)
        btn.original_color = color
        btn.bind("<Enter>", lambda e: self._on_button_enter(e))
        btn.bind("<Leave>", lambda e: self._on_button_leave(e))
        try:
            btn.configure(borderwidth=0, highlightbackground=color)
        except Exception:
            pass
        return btn

    def _on_button_enter(self, e):
        """Handle button hover enter event."""
        if e.widget.original_color in [self.colors['primary'], self.colors['success']]:
            e.widget['background'] = self.colors['info']
            e.widget['activebackground'] = self.colors['info']
        else:
            e.widget['background'] = self.colors['primary']
            e.widget['activebackground'] = self.colors['primary']

    def _on_button_leave(self, e):
        """Handle button hover leave event."""
        e.widget['background'] = e.widget.original_color
        e.widget['activebackground'] = e.widget.original_color

class CustomMessageBox:
    def __init__(self, parent, title, message, type="info", buttons=None):
        self.result = None

        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x300")
        self.dialog.configure(bg="#2C2F33")
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.dialog.resizable(False, False)

        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f'{width}x{height}+{x}+{y}')

        main_frame = tk.Frame(self.dialog, bg="#2C2F33", padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)

        content_frame = tk.Frame(main_frame, bg="#2C2F33")
        content_frame.pack(fill="both", expand=True, pady=(0, 20))

        icon_text = {
            "info": "ⓘ",
            "warning": "⚠️",
            "error": "❌",
            "success": "✅",
            "question": "❓"
        }

        icon_font = ("Arial", 48, "bold")
        if type == "info":
            icon_font = ("Arial", 72, "bold")
        icon_label = tk.Label(
            content_frame,
            text=icon_text.get(type, "I"),
            font=icon_font,
            bg="#2C2F33",
            fg="#FFFFFF"
        )
        icon_label.pack(pady=(0, 10))

        message_label = tk.Label(
            content_frame,
            text=message,
            font=("Arial", 12),
            bg="#2C2F33",
            fg="#FFFFFF",
            wraplength=350,
            justify="center"
        )
        message_label.pack()

        button_frame = tk.Frame(main_frame, bg="#2C2F33")
        button_frame.pack(pady=(0, 10), anchor="center")

        if buttons is None:
            buttons = [("OK", "ok")]

        for i, (text, command) in enumerate(buttons):
            btn = tk.Button(
                button_frame,
                text=text,
                command=lambda cmd=command: self.button_click(cmd),
                bg="#4CAF50" if command == "ok" else "#f44336",
                fg="white",
                font=("Arial", 11, "bold"),
                width=10,
                height=2,
                relief="flat",
                cursor="hand2"
            )
            btn.pack(side="left", padx=10, anchor="center")

            def on_enter(e):
                e.widget['background'] = '#45a049' if e.widget['text'] == "OK" else '#e53935'

            def on_leave(e):
                e.widget['background'] = '#4CAF50' if e.widget['text'] == "OK" else '#f44336'

            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)

        self.dialog.bind("<Escape>", lambda e: self.button_click("cancel"))

        self.dialog.wait_window()

    def button_click(self, command):
        self.result = command
        self.dialog.destroy()

# All message box functions are now in ui_components.py - no need to duplicate here

if __name__ == "__main__":
    root = tk.Tk()
    app = InventoryApp(root)
    root.mainloop()