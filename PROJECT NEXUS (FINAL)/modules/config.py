"""
Configuration module for Project Nexus.
Handles configuration loading and constants.
"""
import os
import configparser

# Load configuration
config = configparser.ConfigParser()
# Get the parent directory (project root) where config.ini is located
config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.ini")
config.read(config_path)

# Credentials
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME") or config.get("credentials", "admin_username")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD") or config.get("credentials", "admin_password")
STORE_LOCATION = os.environ.get("STORE_LOCATION") or config.get("store", "location")

# Database paths
os.makedirs(os.path.join(os.getcwd(), "DATABASE"), exist_ok=True)
INVENTORY_DB = os.path.join(os.getcwd(), "DATABASE", "inventory.db")
SALES_DB = os.path.join(os.getcwd(), "DATABASE", "sales.db")

# UI Colors
COLORS = {
    'primary': "#4CAF50",    # Green for main actions
    'secondary': "#2196F3",  # Blue for secondary actions
    'danger': "#f44336",     # Red for delete/cancel
    'warning': "#FF9800",    # Orange for warnings
    'success': "#4CAF50",    # Green for success
    'info': "#2196F3",       # Blue for information
    'dark': "#333333",       # Dark for text
    'light': "#f0f0f0"       # Light for backgrounds
}

# UI Theme
BG_COLOR = "#f0f0f0"
TEXT_COLOR = "#000000"
BUTTON_BG = "#4a90e2"

# Application settings
APP_TITLE = "Project Nexus: Inventory & POS System"
DEFAULT_GEOMETRY = "800x600"
MIN_SIZE = (600, 400)

