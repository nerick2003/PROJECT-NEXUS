"""
Barcode scanning module for Project Nexus.
Handles barcode scanning with fallback support.
"""
import os

# Try to import pyzbar, with fallback for Windows DLL issues
try:
    from pyzbar.pyzbar import decode
    PYZBAR_AVAILABLE = True
except (ImportError, FileNotFoundError, OSError):
    PYZBAR_AVAILABLE = False
    # Try to use OpenCV's barcode detector as fallback
    try:
        import cv2
        # Check if opencv-contrib-python is available with barcode support
        if hasattr(cv2, 'barcode') and hasattr(cv2.barcode, 'BarcodeDetector'):
            barcode_detector = cv2.barcode.BarcodeDetector()
            
            def decode(frame):
                """Fallback decode function using OpenCV's barcode detector."""
                retval, decoded_info, decoded_type, points = barcode_detector.detectAndDecode(frame)
                if retval:
                    # Return in pyzbar-like format
                    class Barcode:
                        def __init__(self, data):
                            self.data = data.encode('utf-8')
                    return [Barcode(decoded_info)]
                return []
            PYZBAR_AVAILABLE = True
        else:
            raise ImportError("OpenCV barcode detector not available")
    except (ImportError, AttributeError):
        # If both fail, create a dummy decode function that shows an error
        def decode(frame):
            """Dummy decode function that raises an informative error."""
            raise ImportError(
                "Barcode scanning is not available. Please install the required DLL files:\n\n"
                "For Windows:\n"
                "1. Download libiconv.dll and libzbar-64.dll from:\n"
                "   https://github.com/NuGet/Home/issues/10881\n"
                "   OR install from: https://sourceforge.net/projects/zbar/files/\n"
                "2. Place the DLL files in your Python site-packages/pyzbar folder\n"
                "   OR in your system PATH\n\n"
                "Alternatively, install opencv-contrib-python:\n"
                "   pip install opencv-contrib-python"
            )
        PYZBAR_AVAILABLE = False


def get_pyzbar_error_message():
    """Get a helpful error message for missing pyzbar DLLs."""
    try:
        import site
        site_packages = site.getsitepackages()[0] if site.getsitepackages() else ""
        pyzbar_path = os.path.join(site_packages, "pyzbar") if site_packages else "Python site-packages/pyzbar"
    except:
        pyzbar_path = "Python site-packages/pyzbar"
    
    return (
        "Barcode scanning is not available. The required DLL files are missing.\n\n"
        "To fix this on Windows:\n"
        "1. Download libiconv.dll and libzbar-64.dll from:\n"
        "   https://sourceforge.net/projects/zbar/files/\n"
        "   OR from: https://github.com/NuGet/Home/issues/10881\n"
        f"2. Place them in: {pyzbar_path}\n"
        "   OR in your system PATH\n\n"
        "Alternatively, install opencv-contrib-python:\n"
        "   pip install opencv-contrib-python\n\n"
        "Then restart the application."
    )

