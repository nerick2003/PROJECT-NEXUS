"""
Reports module for Project Nexus.
Handles generation of Excel and PDF reports.
"""
import os
import re
from datetime import datetime
from tkinter import messagebox
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from .database import get_sales_data
from .ui_components import show_success


def clean_sales_items(items_string):
    """Clean sales items string by removing box drawing characters."""
    cleaned_items = '\n'.join([
        re.sub(r'[║╔╗╚╝╠╣═]+', '', line).strip()
        for line in items_string.split('\n')
        if line.strip() and not re.match(r'^[╔╗╚╝╠╣═]+$', line.strip())
    ])
    return cleaned_items


def prepare_sales_data_for_export(sales):
    """Prepare sales data for export, returning cleaned data and total sales."""
    data = []
    total_sales = 0
    for sale in sales:
        date, items, total, money_entered, change = sale
        cleaned_items = clean_sales_items(items)
        data.append({
            'date': date,
            'items': cleaned_items,
            'total': total,
            'money_entered': money_entered,
            'change': change
        })
        total_sales += total
    return data, total_sales


def export_sales_to_excel(sales_data=None, filename=None, parent=None):
    """Export sales data to Excel file."""
    try:
        if sales_data is None:
            sales_data = get_sales_data()
        
        if not sales_data:
            messagebox.showinfo("No Sales", "No sales data available to export.")
            return None
        
        if filename is None:
            filename = f"sales_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sales Report"
        
        # Set column widths
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 40
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15
        
        # Headers
        headers = ['Date', 'Items', 'Total', 'Money Received', 'Change']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col)
            cell.value = header
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
            cell.alignment = Alignment(horizontal='center')
        
        # Data
        data, total_sales = prepare_sales_data_for_export(sales_data)
        for row, sale in enumerate(data, 2):
            ws.cell(row=row, column=1, value=sale['date'])
            ws.cell(row=row, column=2, value=sale['items'])
            ws.cell(row=row, column=3, value=f"₱{sale['total']:.2f}")
            ws.cell(row=row, column=4, value=f"₱{sale['money_entered']:.2f}")
            ws.cell(row=row, column=5, value=f"₱{sale['change']:.2f}")
        
        # Summary
        summary_row = len(sales_data) + 3
        ws.cell(row=summary_row, column=1, value="Total Sales:")
        ws.cell(row=summary_row, column=2, value=f"₱{total_sales:.2f}")
        ws.cell(row=summary_row, column=1).font = Font(bold=True)
        ws.cell(row=summary_row, column=2).font = Font(bold=True)
        
        ws.cell(row=summary_row + 1, column=1, value="Number of Transactions:")
        ws.cell(row=summary_row + 1, column=2, value=len(sales_data))
        ws.cell(row=summary_row + 1, column=1).font = Font(bold=True)
        ws.cell(row=summary_row + 1, column=2).font = Font(bold=True)
        
        wb.save(filename)
        if parent:
            show_success(parent, f"Sales report exported to {filename}")
        return filename
        
    except Exception as e:
        messagebox.showerror("Export Error", f"Failed to export sales data: {str(e)}")
        return None


def export_sales_to_pdf(sales_data=None, filename=None, parent=None):
    """Export sales data to PDF file."""
    try:
        if sales_data is None:
            sales_data = get_sales_data()
        
        if not sales_data:
            messagebox.showinfo("No Sales", "No sales data available to export.")
            return None
        
        if filename is None:
            filename = f"sales_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        data, total_sales = prepare_sales_data_for_export(sales_data)
        
        doc = SimpleDocTemplate(filename, pagesize=letter)
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#333333'),
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        
        # Title
        title = Paragraph("Sales Report", title_style)
        elements.append(title)
        elements.append(Spacer(1, 12))
        
        # Table data
        table_data = [['Date', 'Items', 'Total', 'Money Received', 'Change']]
        
        for sale in data:
            table_data.append([
                sale['date'],
                sale['items'],
                f"₱{sale['total']:.2f}",
                f"₱{sale['money_entered']:.2f}",
                f"₱{sale['change']:.2f}"
            ])
        
        # Create table
        table = Table(table_data, colWidths=[100, 200, 80, 80, 80])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 20))
        
        # Summary
        summary = Paragraph(
            f"<b>Total Sales: ₱{total_sales:.2f}</b><br/>"
            f"<b>Number of Transactions: {len(sales_data)}</b>",
            styles['Normal']
        )
        elements.append(summary)
        
        doc.build(elements)
        
        if parent:
            show_success(parent, f"Sales report exported to {filename}")
        return filename
        
    except Exception as e:
        messagebox.showerror("Export Error", f"Failed to export sales data: {str(e)}")
        return None


def generate_daily_sales_excel(date=None, parent=None):
    """Generate daily sales Excel report."""
    try:
        if date is None:
            date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Get today's sales
        from datetime import timedelta
        cutoff_date = date.strftime("%Y-%m-%d %H:%M:%S")
        sales = get_sales_data()
        today_sales = [
            sale for sale in sales
            if sale[0] >= cutoff_date
        ]
        
        if not today_sales:
            messagebox.showinfo("No Sales", "No sales data available for today.")
            return None
        
        filename = f"daily_sales_report_{date.strftime('%Y%m%d')}.xlsx"
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Daily Sales Report"
        
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 40
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15
        
        ws['A1'] = f"Daily Sales Report - {date.strftime('%Y-%m-%d')}"
        ws['A1'].font = Font(size=14, bold=True)
        ws.merge_cells('A1:E1')
        ws['A1'].alignment = Alignment(horizontal='center')
        
        headers = ['Time', 'Items', 'Total', 'Money Received', 'Change']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col)
            cell.value = header
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
            cell.alignment = Alignment(horizontal='center')
        
        total_sales = 0
        for row, sale in enumerate(today_sales, 3):
            date_str, items, total, money_entered, change = sale
            cleaned_items = clean_sales_items(items)
            ws.cell(row=row, column=1, value=date_str)
            ws.cell(row=row, column=2, value=cleaned_items)
            ws.cell(row=row, column=3, value=f"₱{total:.2f}")
            ws.cell(row=row, column=4, value=f"₱{money_entered:.2f}")
            ws.cell(row=row, column=5, value=f"₱{change:.2f}")
            total_sales += total
        
        for row in ws.iter_rows(min_row=3, max_row=ws.max_row, min_col=2, max_col=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
        
        summary_row = len(today_sales) + 4
        ws.cell(row=summary_row, column=1, value="Total Sales:")
        ws.cell(row=summary_row, column=2, value=f"₱{total_sales:.2f}")
        ws.cell(row=summary_row, column=1).font = Font(bold=True)
        ws.cell(row=summary_row, column=2).font = Font(bold=True)
        
        ws.cell(row=summary_row + 1, column=1, value="Number of Transactions:")
        ws.cell(row=summary_row + 1, column=2, value=len(today_sales))
        ws.cell(row=summary_row + 1, column=1).font = Font(bold=True)
        ws.cell(row=summary_row + 1, column=2).font = Font(bold=True)
        
        wb.save(filename)
        return filename
        
    except Exception as e:
        messagebox.showerror("Export Error", f"Failed to generate daily sales report: {str(e)}")
        return None

