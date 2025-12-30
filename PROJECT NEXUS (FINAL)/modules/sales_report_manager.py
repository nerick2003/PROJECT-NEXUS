"""
Sales Report Management module for Project Nexus.
Handles sales reports, exports, and email functionality.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from .database import get_sales_data
from .reports import export_sales_to_excel, export_sales_to_pdf, generate_daily_sales_excel
from .email_service import send_email_with_attachment, get_email_config
from .ui_components import create_button, center_window, show_success
from .config import COLORS


class SalesReportManager:
    """Manages sales reports and exports."""
    
    def __init__(self, root, colors, bg_color, text_color):
        self.root = root
        self.colors = colors
        self.bg_color = bg_color
        self.text_color = text_color
        
    def show_menu(self):
        """Display sales records menu."""
        menu = tk.Toplevel(self.root)
        menu.title("Sales Records")
        menu.geometry("400x500")
        menu.configure(bg=self.bg_color)
        menu.resizable(False, False)
        center_window(menu)

        title_frame = tk.Frame(menu, bg=self.bg_color)
        title_frame.pack(pady=20)

        tk.Label(title_frame, text="Sales Records", font=("Arial", 16, "bold"),
                bg=self.bg_color, fg=self.text_color).pack()

        date_frame = tk.Frame(menu, bg=self.bg_color)
        date_frame.pack(pady=10)

        tk.Label(date_frame, text="Select Date Range:", font=("Arial", 12, "bold"),
                bg=self.bg_color, fg=self.text_color).pack(pady=(0, 10))

        quick_select_frame = tk.Frame(menu, bg=self.bg_color)
        quick_select_frame.pack(pady=5)

        create_button(quick_select_frame, "Today's Sales", lambda: self.show_sales_data(1), self.colors['primary'], width=18, height=2).pack(pady=6, padx=8, fill="x")
        create_button(quick_select_frame, "Last 7 Days", lambda: self.show_sales_data(7), self.colors['primary'], width=18, height=2).pack(pady=6, padx=8, fill="x")
        create_button(quick_select_frame, "Last 15 Days", lambda: self.show_sales_data(15), self.colors['primary'], width=18, height=2).pack(pady=6, padx=8, fill="x")
        create_button(quick_select_frame, "Last 30 Days", lambda: self.show_sales_data(30), self.colors['primary'], width=18, height=2).pack(pady=6, padx=8, fill="x")

        export_frame = tk.Frame(menu, bg=self.bg_color)
        export_frame.pack(pady=20)

        tk.Label(export_frame, text="Export Options:", font=("Arial", 12, "bold"),
                bg=self.bg_color, fg=self.text_color).pack(pady=(0, 10))

        create_button(export_frame, "Export to Excel", self.export_sales_to_excel, self.colors['success'], width=18, height=2).pack(pady=6, padx=8, fill="x")
        create_button(export_frame, "Export to PDF", self.export_sales_to_pdf, self.colors['warning'], width=18, height=2).pack(pady=6, padx=8, fill="x")

    def show_sales_data(self, days):
        """Display sales data for specified number of days."""
        sales = get_sales_data(days)
        if not sales:
            messagebox.showinfo("No Sales", f"No sales data available for the last {days} days.")
            return

        self._create_sales_window(f"Sales Report - Last {days} Days", sales)

    def show_sales_data_custom(self, start_date, end_date):
        """Display sales data for custom date range."""
        from datetime import datetime
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        days = (datetime.now() - start_dt).days
        sales = get_sales_data(days)
        filtered_sales = [sale for sale in sales if start_date <= sale[0][:10] <= end_date]
        
        if not filtered_sales:
            messagebox.showinfo("No Sales", f"No sales data available for the selected date range.")
            return

        self._create_sales_window(f"Sales Report - {start_date} to {end_date}", filtered_sales)

    def _create_sales_window(self, title, sales_data):
        """Create a window to display sales data."""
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

        title_label = tk.Label(main_frame, text=title, font=("Arial", 16, "bold"),
                             bg=self.bg_color, fg=self.text_color)
        title_label.pack(pady=(0, 20))

        tree_frame = tk.Frame(main_frame, bg=self.bg_color)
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

        total_sales = 0
        for sale in sales_data:
            date, items, total, money_entered, change = sale
            tree.insert("", "end", values=(date, items, f"₱{total:.2f}", f"₱{money_entered:.2f}", f"₱{change:.2f}"))
            total_sales += total

        summary_label = tk.Label(main_frame,
                                text=f"Total Sales: ₱{total_sales:.2f} | Transactions: {len(sales_data)}",
                                font=("Arial", 12, "bold"),
                                bg=self.bg_color,
                                fg=self.text_color)
        summary_label.pack(pady=10)

        tk.Button(sales_window, text="Close", command=sales_window.destroy,
                 bg=self.colors['danger'], fg="white", font=("Arial", 10, "bold")).pack(pady=10)

    def export_sales_to_excel(self):
        """Export sales data to Excel."""
        export_sales_to_excel(parent=self.root)

    def export_sales_to_pdf(self):
        """Export sales data to PDF."""
        export_sales_to_pdf(parent=self.root)

    def email_daily_sales_report(self):
        """Email daily sales report."""
        try:
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            
            excel_file = generate_daily_sales_excel(today, self.root)
            if not excel_file:
                return
            
            sender_email, _, recipient_email = get_email_config()
            
            cutoff_date = today.strftime("%Y-%m-%d %H:%M:%S")
            sales = get_sales_data()
            today_sales = [sale for sale in sales if sale[0] >= cutoff_date]
            total_sales = sum(sale[2] for sale in today_sales)
            
            subject = f"Daily Sales Report - {today.strftime('%Y-%m-%d')}"
            body = f"Please find attached the daily sales report for {today.strftime('%Y-%m-%d')}.\n\n"
            body += f"Total Sales: ₱{total_sales:.2f}\n"
            body += f"Number of Transactions: {len(today_sales)}\n\n"
            body += "Thank you for using Project Nexus!"
            
            if send_email_with_attachment(recipient_email, subject, body, excel_file, self.root):
                try:
                    import os
                    os.remove(excel_file)
                except:
                    pass
                    
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")

