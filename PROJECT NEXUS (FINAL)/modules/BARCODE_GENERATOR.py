import os
from barcode import Code128
from barcode.writer import ImageWriter
import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
from tkinter import ttk
import tkinter.font as tkfont

def generate_barcode(item_name):
    barcode_data = item_name
    barcode = Code128(barcode_data, writer=ImageWriter())
    file_name = f"{item_name}_barcode"
    folder_path = os.path.join(os.getcwd(), "FROM GENERATOR")
    os.makedirs(folder_path, exist_ok=True)
    save_path = os.path.join(folder_path, f"{file_name}.png")
    barcode.save(save_path)
    messagebox.showinfo("Success", f"Barcode saved as {save_path}")

def on_generate():
    item_name = entry_item_name.get().strip()
    if not item_name:
        messagebox.showerror("Error", "Please enter the item name.")
        return
    generate_barcode(item_name)

root = tk.Tk()
root.title("Barcode Generator")
root.geometry("400x300")
root.configure(bg="#f0f0f0")

style = ttk.Style()
style.configure("TButton", padding=10, font=('Helvetica', 10))
style.configure("TLabel", font=('Helvetica', 10))
style.configure("TEntry", padding=5, justify='center')

main_frame = ttk.Frame(root, padding="20")
main_frame.pack(fill=tk.BOTH, expand=True)

center_frame = ttk.Frame(main_frame)
center_frame.pack(expand=True)

title_font = tkfont.Font(family="Helvetica", size=16, weight="bold")
title_label = ttk.Label(center_frame, text="Barcode Generator", font=title_font)
title_label.pack(pady=(0, 20))

input_frame = ttk.Frame(center_frame)
input_frame.pack(pady=10)

ttk.Label(input_frame, text="Item Name:").pack(anchor=tk.CENTER)
entry_item_name = ttk.Entry(input_frame, width=40, justify='center')
entry_item_name.pack(pady=(5, 10))

generate_button = ttk.Button(center_frame, text="Generate Barcode", command=on_generate, style="TButton")
generate_button.pack(pady=20)

status_bar = ttk.Label(root, text="Ready to generate barcodes", relief=tk.SUNKEN, anchor=tk.CENTER, padding=(5, 2))
status_bar.pack(side=tk.BOTTOM, fill=tk.X)

root.update_idletasks()
width = root.winfo_width()
height = root.winfo_height()
x = (root.winfo_screenwidth() // 2) - (width // 2)
y = (root.winfo_screenheight() // 2) - (height // 2)
root.geometry(f'{width}x{height}+{x}+{y}')

root.mainloop()