# Main File Refactoring Plan

## Current Status
- Main file: **3111 lines** (still too large!)
- Created modules:
  - ✅ `login_screen.py` - Login and mode selection
  - ✅ `inventory_manager.py` - Inventory CRUD operations
  - ✅ `pos_manager.py` - Point of Sale operations
  - ✅ `barcode_manager.py` - Barcode scanning
  - ✅ `sales_report_manager.py` - Sales reports and exports
  - ✅ `utils.py` - Backup, restore, barcode generation

## Next Steps

The main `InventoryApp` class needs to be refactored to:
1. Remove `QuantityPromptDialog` (moved to `ui_components.py`)
2. Remove duplicate message box functions (already in `ui_components.py`)
3. Replace all methods with calls to the manager classes
4. Keep only coordination logic

## Target Structure

```python
class InventoryApp:
    def __init__(self, root):
        # Initialize managers
        self.login_screen = LoginScreen(root, self.on_login_success)
        self.inventory_manager = InventoryManager(...)
        self.pos_manager = POSManager(...)
        self.barcode_manager = BarcodeManager(...)
        self.sales_report_manager = SalesReportManager(...)
        
    def on_login_success(self):
        # Show mode selector
        ModeSelector(self.root, self.on_mode_selected).show()
        
    def on_mode_selected(self, mode):
        # Show appropriate screen
        if mode == "inventory":
            self.inventory_manager.show_screen()
        else:
            self.pos_manager.show_screen()
```

## Estimated Reduction
- **Current**: 3111 lines
- **Target**: ~500-800 lines (coordination only)
- **Reduction**: ~2300-2600 lines (75-85% reduction!)

