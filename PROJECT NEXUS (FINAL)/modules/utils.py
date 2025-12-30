"""
Utility functions for Project Nexus.
Handles backup, restore, and barcode generation.
"""
import os
import shutil
from .config import INVENTORY_DB
from .database import get_all_inventory_for_display
from .ui_components import show_error, show_success, ask_yes_no


def backup_inventory(root):
    """Creates a backup of the inventory database."""
    if os.path.exists(INVENTORY_DB):
        backup_file = os.path.join(os.path.dirname(INVENTORY_DB), f"{os.path.basename(INVENTORY_DB)}.backup")
        shutil.copy2(INVENTORY_DB, backup_file)
        show_success(root, "Inventory backup created successfully!")
    else:
        show_error(root, "Inventory database not found!")


def restore_inventory(root, on_restore_complete=None):
    """Restores the inventory database from a backup."""
    backup_file = os.path.join(os.path.dirname(INVENTORY_DB), f"{os.path.basename(INVENTORY_DB)}.backup")
    if os.path.exists(backup_file):
        confirm = ask_yes_no(root, "Are you sure you want to restore from backup? This will overwrite current inventory.")
        if confirm == "yes":
            shutil.copy2(backup_file, INVENTORY_DB)
            show_success(root, "Inventory restored successfully!")
            if on_restore_complete:
                on_restore_complete()
    else:
        show_error(root, "No backup file found!")


def generate_barcodes(root):
    """Generates barcodes for all items in the inventory."""
    from barcode import Code128
    from barcode.writer import ImageWriter

    confirm = ask_yes_no(root, "Are you sure you want to generate barcodes for all items?")
    if confirm != "yes":
        return

    if not os.path.exists("FOR SALE"):
        os.makedirs("FOR SALE")

    items = get_all_inventory_for_display()

    for item in items:
        name = item[0]
        barcode_file = os.path.join("FOR SALE", f"{name}.png")

        try:
            if not os.path.exists(barcode_file):
                barcode = Code128(name, writer=ImageWriter())
                barcode.save(barcode_file.replace(".png", ""))
        except Exception as e:
            show_error(root, f"Failed to generate barcode for {name}: {str(e)}")
            continue

    show_success(root, "Barcodes generated and saved in the 'FOR SALE' folder.")

