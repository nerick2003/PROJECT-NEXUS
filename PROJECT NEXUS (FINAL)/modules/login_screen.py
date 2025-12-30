"""
Login Screen module for Project Nexus.
Handles user authentication and mode selection.
"""
import tkinter as tk
from tkinter import ttk
from .config import ADMIN_USERNAME, ADMIN_PASSWORD
from .ui_components import center_window


class LoginScreen:
    """Handles login screen and authentication."""
    
    def __init__(self, root, on_login_success):
        self.root = root
        self.on_login_success = on_login_success
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.password_entry = None
        self.error_label = None
        
    def show(self):
        """Display the login screen."""
        self._clear_window()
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
        """Validate login credentials."""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        if not username or not password:
            self.error_label.configure(text="Please enter both username and password")
            return

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            self.error_label.configure(text="")
            self.on_login_success()
        else:
            self.error_label.configure(text="Invalid username or password")
            self.password_var.set("")
            self.password_entry.focus_set()

    def _clear_window(self):
        """Clear all widgets from the root window."""
        for widget in self.root.winfo_children():
            widget.destroy()


class ModeSelector:
    """Handles mode selection dialog."""
    
    def __init__(self, parent, on_mode_selected):
        self.parent = parent
        self.on_mode_selected = on_mode_selected
        self.result = None
        
    def show(self):
        """Show mode selection dialog."""
        mode_window = tk.Toplevel(self.parent)
        mode_window.title("Select Mode")
        mode_window.geometry("420x420")
        mode_window.configure(bg="#1a1a1a")
        mode_window.resizable(False, False)
        mode_window.grab_set()
        center_window(mode_window)

        main_frame = tk.Frame(mode_window, bg="#1a1a1a", padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)

        title_frame = tk.Frame(main_frame, bg="#1a1a1a")
        title_frame.pack(pady=(0, 20))

        ttk.Separator(title_frame, orient="horizontal").pack(fill="x", pady=(0, 10))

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

        ttk.Separator(title_frame, orient="horizontal").pack(fill="x", pady=(10, 0))

        mode_frame = tk.Frame(main_frame, bg="#2d2d2d", padx=10, pady=10)
        mode_frame.pack(fill="x", expand=False)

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
                font=("Helvetica", 9),
                fg="#b0b0b0",
                bg="#2d2d2d"
            )
            desc_label.pack(pady=(3, 0))

            def on_enter(e):
                btn.configure(bg=hover_color)

            def on_leave(e):
                btn.configure(bg=color)

            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)

        create_mode_button(
            mode_frame,
            "📦 Inventory Management",
            "Manage your inventory items",
            lambda: self._select_mode(mode_window, "inventory"),
            "#4CAF50",
            "#45a049"
        )

        create_mode_button(
            mode_frame,
            "💰 Point of Sale",
            "Process sales and transactions",
            lambda: self._select_mode(mode_window, "selling"),
            "#2196F3",
            "#1976D2"
        )

        mode_window.bind("<Escape>", lambda e: mode_window.destroy())

    def _select_mode(self, window, mode):
        """Handle mode selection."""
        window.destroy()
        self.on_mode_selected(mode)

