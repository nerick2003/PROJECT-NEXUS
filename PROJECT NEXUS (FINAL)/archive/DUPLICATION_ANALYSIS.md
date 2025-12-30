# Code Duplication Analysis

## Major Duplications Found

### 1. **Duplicate `create_button` Functions** (CRITICAL)
- **Location**: `PROJECT_NEXUS.py` lines 812, 1223, 1464
- **Issue**: Three different local `create_button` functions defined
- **Solution**: Use the one from `ui_components.py` (line 151)
- **Impact**: ~60 lines of duplicate code

### 2. **Direct Database Connections** (HIGH PRIORITY)
- **Count**: 13 instances of `sqlite3.connect()` instead of using `get_db_connection()`
- **Locations**: 
  - Line 936: `update_inventory_treeview`
  - Line 1191: `edit_item` 
  - Line 1267: `delete_item`
  - Line 1429: `update_treeview` (selling screen)
  - Line 1587: `on_item_double_click`
  - Line 1648: `add_to_cart`
  - Line 1760: `process_sale` (SALES_DB)
  - Line 1770: `process_sale` (INVENTORY_DB)
  - Line 2319: `update_inventory_with_barcode`
  - Line 2565: `show_sales_data`
  - Line 2636: `show_sales_data`
  - Line 2723: `_get_all_sales_data`
  - Line 2811: `generate_barcodes`
- **Solution**: Replace all with `get_db_connection()` context manager
- **Impact**: Better error handling, automatic connection cleanup

### 3. **Repeated Database Queries** (MEDIUM PRIORITY)
- **Pattern**: `SELECT quantity FROM inventory WHERE name = ?`
  - Used in: `add_item`, `update_inventory_with_barcode`, `process_sale`, `add_to_cart`
  - **Solution**: Create helper function `check_item_exists(name)` or use `get_inventory_item()`
  
- **Pattern**: `SELECT quantity, price FROM inventory WHERE name = ?`
  - Used in: `on_item_double_click`, `add_to_cart`
  - **Solution**: Use `get_inventory_item()` and extract needed fields

- **Pattern**: `SELECT name, quantity, price FROM inventory WHERE LOWER(name) LIKE ?`
  - Used in: `update_treeview` (selling screen)
  - **Solution**: Create `search_inventory_items(search_term)` function

### 4. **Repeated Error Handling Patterns** (LOW PRIORITY)
- Similar try-except blocks for database operations
- Could be standardized but less critical

### 5. **Repeated UI Patterns** (LOW PRIORITY)
- Similar window centering code
- Similar frame creation patterns
- Already have `center_window()` in `ui_components.py` but not always used

## Refactoring Plan

### Phase 1: Fix `create_button` Duplication
1. Remove all local `create_button` functions
2. Import and use the one from `ui_components.py`
3. Update all calls to match the signature

### Phase 2: Replace Direct Database Connections
1. Replace all `sqlite3.connect()` with `get_db_connection()`
2. Use context manager pattern consistently
3. Remove manual `conn.close()` calls

### Phase 3: Consolidate Database Queries
1. Add helper functions to `database.py`:
   - `check_item_exists(name)` -> returns bool
   - `get_item_quantity_and_price(name)` -> returns (quantity, price) or None
   - `search_inventory_items(search_term)` -> returns filtered items
2. Replace direct queries with these functions

### Phase 4: Use Existing Module Functions
1. Replace `update_inventory_with_barcode` logic with `add_inventory_item` or `update_inventory_quantity`
2. Use `get_sales_data()` instead of direct queries
3. Use `get_inventory_items()` where applicable

## Estimated Impact

- **Lines Removed**: ~200-300 lines of duplicate code
- **Maintainability**: Significantly improved
- **Error Handling**: More consistent
- **Performance**: Minimal impact (slight improvement from connection pooling)

