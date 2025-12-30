"""
Helper script to install pyzbar DLL files on Windows.

This script helps you download and install the required DLL files for pyzbar on Windows.
"""

import os
import sys
import urllib.request
import shutil
from pathlib import Path

def get_pyzbar_path():
    """Get the path to the pyzbar package directory."""
    try:
        import site
        site_packages = site.getsitepackages()[0] if site.getsitepackages() else None
        if site_packages:
            pyzbar_path = os.path.join(site_packages, "pyzbar")
            if os.path.exists(pyzbar_path):
                return pyzbar_path
    except:
        pass
    
    # Fallback: try to find pyzbar in common locations
    python_lib = os.path.join(sys.exec_prefix, "Lib", "site-packages", "pyzbar")
    if os.path.exists(python_lib):
        return python_lib
    
    return None

def main():
    print("=" * 60)
    print("pyzbar DLL Installation Helper for Windows")
    print("=" * 60)
    print()
    
    pyzbar_path = get_pyzbar_path()
    
    if not pyzbar_path:
        print("ERROR: Could not find pyzbar installation directory.")
        print("\nPlease install pyzbar first:")
        print("  pip install pyzbar")
        return
    
    print(f"Found pyzbar at: {pyzbar_path}")
    print()
    
    # Check if DLLs already exist
    libzbar_dll = os.path.join(pyzbar_path, "libzbar-64.dll")
    libiconv_dll = os.path.join(pyzbar_path, "libiconv.dll")
    
    if os.path.exists(libzbar_dll) and os.path.exists(libiconv_dll):
        print("✓ DLL files already exist!")
        print(f"  - {libzbar_dll}")
        print(f"  - {libiconv_dll}")
        print("\nIf you're still experiencing issues, try:")
        print("  1. Restart your Python application")
        print("  2. Place the DLLs in your system PATH")
        print("  3. Install opencv-contrib-python as an alternative:")
        print("     pip install opencv-contrib-python")
        return
    
    print("DLL files are missing. Here's how to install them:")
    print()
    print("OPTION 1: Manual Installation (Recommended)")
    print("-" * 60)
    print("1. Download the DLL files from one of these sources:")
    print("   - https://sourceforge.net/projects/zbar/files/")
    print("   - https://github.com/NuGet/Home/issues/10881")
    print()
    print("2. You need these files:")
    print("   - libzbar-64.dll")
    print("   - libiconv.dll")
    print()
    print(f"3. Copy them to: {pyzbar_path}")
    print()
    print("OPTION 2: Use OpenCV Contrib (Alternative)")
    print("-" * 60)
    print("Install opencv-contrib-python which includes barcode detection:")
    print("  pip install opencv-contrib-python")
    print()
    print("Then restart your application.")
    print()
    print("OPTION 3: System PATH")
    print("-" * 60)
    print("Place the DLL files in a directory that's in your system PATH,")
    print("or in the same directory as your Python executable.")
    print()
    
    # Try to provide direct download links (if available)
    print("\n" + "=" * 60)
    print("Quick Links:")
    print("=" * 60)
    print("ZBar Windows binaries:")
    print("  https://sourceforge.net/projects/zbar/files/")
    print()
    print("libiconv for Windows:")
    print("  https://github.com/NuGet/Home/issues/10881")
    print()
    print("After downloading, extract and copy the DLL files to:")
    print(f"  {pyzbar_path}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInstallation cancelled.")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

