"""
UI Components module for Project Nexus.
Contains reusable UI components and helper functions.
"""
import tkinter as tk
from tkinter import messagebox, ttk


class CustomMessageBox:
    """Custom styled message box."""
    def __init__(self, parent, title, message, msg_type="info", buttons=None):
        self.result = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x200")
        self.dialog.configure(bg="#2C2F33")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        self.dialog.resizable(False, False)

        # Center the window
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f'{width}x{height}+{x}+{y}')

        main_frame = tk.Frame(self.dialog, bg="#2C2F33", padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)

        # Icon mapping
        icons = {
            "info": "ℹ",
            "warning": "⚠",
            "error": "✕",
            "success": "✓",
            "question": "?"
        }

        content_frame = tk.Frame(main_frame, bg="#2C2F33")
        content_frame.pack(pady=(0, 20))

        icon_font = ("Arial", 48, "bold")
        icon_label = tk.Label(
            content_frame,
            text=icons.get(msg_type, "ℹ"),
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

        for text, command in buttons:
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

            def on_enter(e, btn_text=text):
                e.widget['background'] = '#45a049' if btn_text == "OK" else '#e53935'

            def on_leave(e, btn_text=text):
                e.widget['background'] = '#4CAF50' if btn_text == "OK" else '#f44336'

            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)

        self.dialog.bind("<Escape>", lambda e: self.button_click("cancel"))
        self.dialog.wait_window()

    def button_click(self, command):
        self.result = command
        self.dialog.destroy()


def show_message(parent, title, message, msg_type="info", buttons=None):
    """Show a custom message box and return the result."""
    msg = CustomMessageBox(parent, title, message, msg_type, buttons)
    return msg.result


def show_error(parent, message):
    """Show an error message box."""
    return show_message(parent, "Error", message, "error")


def show_warning(parent, message):
    """Show a warning message box."""
    return show_message(parent, "Warning", message, "warning")


def show_info(parent, message):
    """Show an info message box."""
    return show_message(parent, "Information", message, "info")


def show_success(parent, message):
    """Show a success message box."""
    return show_message(parent, "Success", message, "success")


def ask_question(parent, message):
    """Show a question message box with Yes/No buttons."""
    return show_message(
        parent,
        "Question",
        message,
        "question",
        [("Yes", "yes"), ("No", "no")]
    )


def ask_yes_no(parent, message):
    """Show a Yes/No message box."""
    return show_message(
        parent,
        "Confirm",
        message,
        "question",
        [("Yes", "yes"), ("No", "no")]
    )


def create_button(parent, text, command, color, width=15, height=2, **kwargs):
    """Create a styled button with hover effects."""
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=color,
        fg="white",
        font=("Arial", 11, "bold"),
        width=width,
        height=height,
        relief="flat",
        cursor="hand2",
        **kwargs
    )
    
    def on_enter(e):
        # Lighten color on hover
        if color == "#4CAF50":
            e.widget['background'] = '#45a049'
        elif color == "#f44336":
            e.widget['background'] = '#e53935'
        elif color == "#2196F3":
            e.widget['background'] = '#1976D2'
        else:
            e.widget['background'] = color
    
    def on_leave(e):
        e.widget['background'] = color
    
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn


def center_window(window):
    """Center a window on the screen."""
    window.update_idletasks()
    width = window.winfo_width()
    height = window.winfo_height()
    x = (window.winfo_screenwidth() // 2) - (width // 2)
    y = (window.winfo_screenheight() // 2) - (height // 2)
    window.geometry(f'{width}x{height}+{x}+{y}')


class QuantityPromptDialog:
    """Dialog for prompting quantity when adding items to cart."""
    def __init__(self, parent, item_name, stock_qty, price):
        self.result = None
        self.stock_qty = stock_qty

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add to Cart")
        self.dialog.geometry("400x450")
        self.dialog.configure(bg="#2C2F33")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        center_window(self.dialog)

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
        tk.Label(name_frame, text="📦 Product:", font=("Arial", 12, "bold"),
                bg="#36393F", fg="#FFFFFF").pack(side="left")
        tk.Label(name_frame, text=item_name, font=("Arial", 12),
                bg="#36393F", fg="#FFFFFF").pack(side="right")

        price_frame = tk.Frame(details_frame, bg="#36393F")
        price_frame.pack(fill="x", pady=5)
        tk.Label(price_frame, text="💰 Price:", font=("Arial", 12, "bold"),
                bg="#36393F", fg="#FFFFFF").pack(side="left")
        tk.Label(price_frame, text=f"₱{price:.2f}", font=("Arial", 12),
                bg="#36393F", fg="#FFFFFF").pack(side="right")

        stock_frame = tk.Frame(details_frame, bg="#36393F")
        stock_frame.pack(fill="x", pady=5)
        tk.Label(stock_frame, text="📊 Available:", font=("Arial", 12, "bold"),
                bg="#36393F", fg="#FFFFFF").pack(side="left")
        tk.Label(stock_frame, text=str(stock_qty), font=("Arial", 12),
                bg="#36393F", fg="#FFFFFF").pack(side="right")

        qty_frame = tk.Frame(main_frame, bg="#2C2F33")
        qty_frame.pack(fill="x", pady=(0, 20))

        tk.Label(qty_frame, text="Enter Quantity:", font=("Arial", 12, "bold"),
                bg="#2C2F33", fg="#FFFFFF").pack(pady=(0, 10))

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

        minus_btn = tk.Button(input_frame, text="-", command=lambda: update_qty(-1),
                            bg="#36393F", fg="#FFFFFF", font=("Arial", 12, "bold"),
                            width=3, relief="flat", cursor="hand2")
        minus_btn.pack(side="left", padx=5)

        qty_entry = ttk.Entry(input_frame, textvariable=self.qty_var, width=8,
                            justify="center", font=("Arial", 12))
        qty_entry.pack(side="left", padx=5)

        plus_btn = tk.Button(input_frame, text="+", command=lambda: update_qty(1),
                           bg="#36393F", fg="#FFFFFF", font=("Arial", 12, "bold"),
                           width=3, relief="flat", cursor="hand2")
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

        confirm_btn = tk.Button(button_frame, text="Add to Cart", command=self.confirm,
                              bg="#4CAF50", fg="white", font=("Arial", 12, "bold"),
                              width=15, height=2, relief="flat", cursor="hand2")
        confirm_btn.pack(side="left", padx=10)

        cancel_btn = tk.Button(button_frame, text="Cancel", command=self.cancel,
                             bg="#f44336", fg="white", font=("Arial", 12, "bold"),
                             width=10, height=2, relief="flat", cursor="hand2")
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

