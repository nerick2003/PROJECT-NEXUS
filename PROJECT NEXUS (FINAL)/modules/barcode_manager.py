"""
Barcode Management module for Project Nexus.
Handles all barcode scanning operations.
"""
import tkinter as tk
from tkinter import messagebox
import time
from .database import get_inventory_item
from .barcode_scanner import decode, PYZBAR_AVAILABLE, get_pyzbar_error_message
from .ui_components import create_button, center_window
from .ui_components import QuantityPromptDialog

try:
    import cv2
except ImportError:
    cv2 = None


class BarcodeManager:
    """Manages barcode scanning operations."""
    
    def __init__(self, root, colors, bg_color, text_color):
        self.root = root
        self.colors = colors
        self.bg_color = bg_color
        self.text_color = text_color
        
    def scan_for_inventory(self, on_barcode_detected):
        """Scan barcode for inventory management."""
        barcode_window = tk.Toplevel(self.root)
        barcode_window.title("Scan Barcode")
        barcode_window.geometry("400x300")
        barcode_window.configure(bg=self.bg_color)
        barcode_window.attributes('-topmost', True)
        center_window(barcode_window)

        tk.Label(barcode_window,
                text="Position the barcode in front of the camera\nPress 'q' to cancel scanning",
                font=("Arial", 12),
                bg=self.bg_color,
                fg=self.text_color).pack(pady=10)

        status_label = tk.Label(barcode_window,
                              text="Ready to scan",
                              font=("Arial", 10),
                              bg=self.bg_color,
                              fg=self.text_color)
        status_label.pack(pady=5)

        def on_detected(barcode_data):
            barcode_window.destroy()
            on_barcode_detected(barcode_data)

        button_frame = tk.Frame(barcode_window, bg=self.bg_color)
        button_frame.pack(pady=20)

        scan_button = create_button(button_frame,
                                   "Start Scanning",
                                   lambda: self._scan_barcode(barcode_window, status_label, on_detected),
                                   self.colors['primary'],
                                   width=15,
                                   height=2)
        scan_button.pack(pady=10)

        cancel_button = create_button(button_frame,
                                     "Cancel",
                                     barcode_window.destroy,
                                     self.colors['danger'],
                                     width=10)
        cancel_button.pack(pady=5)

        barcode_window.bind("<Escape>", lambda e: barcode_window.destroy())

    def scan_for_selling(self, on_barcode_detected):
        """Scan barcode for POS/selling."""
        scan_window = tk.Toplevel(self.root)
        scan_window.title("Scan Barcode")
        scan_window.geometry("400x300")
        scan_window.configure(bg=self.bg_color)
        scan_window.attributes('-topmost', True)
        center_window(scan_window)

        tk.Label(scan_window,
                text="Position the barcode in front of the camera\nPress 'q' to cancel scanning",
                font=("Arial", 12),
                bg=self.bg_color,
                fg=self.text_color).pack(pady=10)

        status_label = tk.Label(scan_window,
                              text="Ready to scan",
                              font=("Arial", 10),
                              bg=self.bg_color,
                              fg=self.text_color)
        status_label.pack(pady=5)

        def on_detected(barcode_data):
            try:
                item = get_inventory_item(barcode_data)

                if item is None:
                    status_label.config(text=f"No matching item found for barcode: {barcode_data}", fg="red")
                    scan_window.update()
                    return

                if not isinstance(item, (tuple, list)) or len(item) < 3:
                    status_label.config(text=f"Invalid item data format", fg="red")
                    scan_window.update()
                    return

                item_name = str(item[0])
                stock_qty = int(item[1])
                price = float(item[2])

                if not item_name:
                    status_label.config(text=f"Invalid item name", fg="red")
                    scan_window.update()
                    return

                if stock_qty > 0:
                    scan_window.destroy()
                    on_barcode_detected(item_name, stock_qty, price)
                else:
                    status_label.config(text=f"Item '{item_name}' is out of stock", fg="red")
                    scan_window.update()

            except (ValueError, IndexError, TypeError) as e:
                status_label.config(text=f"Error processing item data: {str(e)}", fg="red")
                scan_window.update()
            except Exception as e:
                status_label.config(text=f"Error: {str(e)}", fg="red")
                scan_window.update()

        button_frame = tk.Frame(scan_window, bg=self.bg_color)
        button_frame.pack(pady=20)

        scan_button = create_button(button_frame,
                                   "Start Scanning",
                                   lambda: self._scan_barcode(scan_window, status_label, on_detected),
                                   self.colors['primary'],
                                   width=15,
                                   height=2)
        scan_button.pack(pady=10)

        cancel_button = create_button(button_frame,
                                     "Cancel",
                                     scan_window.destroy,
                                     self.colors['danger'],
                                     width=10)
        cancel_button.pack(pady=5)

        scan_window.bind("<Escape>", lambda e: scan_window.destroy())

    def _scan_barcode(self, window, status_label, on_barcode_detected):
        """Generic barcode scanning method."""
        if not PYZBAR_AVAILABLE:
            error_msg = get_pyzbar_error_message()
            messagebox.showerror("Barcode Scanning Unavailable", error_msg)
            return

        if cv2 is None:
            messagebox.showerror("Camera Error", "OpenCV (cv2) is not available. Please install opencv-python.")
            return

        try:
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                messagebox.showerror("Camera Error", "Could not open camera. Please check if your camera is connected and not in use by another application.")
                return

            status_label.config(text="Scanning...", fg="blue")
            window.update()

            while True:
                ret, frame = cap.read()
                if not ret:
                    status_label.config(text="Failed to capture frame", fg="red")
                    window.update()
                    break

                try:
                    barcodes = decode(frame)
                    for barcode in barcodes:
                        barcode_data = barcode.data.decode("utf-8")
                        status_label.config(text=f"Barcode detected: {barcode_data}", fg="green")
                        window.update()
                        time.sleep(0.5)
                        cap.release()
                        cv2.destroyAllWindows()
                        on_barcode_detected(barcode_data)
                        return

                    cv2.imshow("Scan Barcode - Press 'q' to cancel", frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        status_label.config(text="Scanning cancelled", fg="orange")
                        window.update()
                        break
                except ValueError as e:
                    error_msg = str(e)
                    if "not enough values to unpack" in error_msg or "too many values to unpack" in error_msg:
                        status_label.config(text=f"Error: Database format issue - {error_msg}", fg="red")
                    else:
                        status_label.config(text=f"Error: {error_msg}", fg="red")
                    window.update()
                    break
                except ImportError as e:
                    error_msg = str(e)
                    if "DLL" in error_msg or "libiconv" in error_msg or "libzbar" in error_msg:
                        messagebox.showerror("Barcode Scanning Error", error_msg)
                    else:
                        status_label.config(text=f"Error: {error_msg}", fg="red")
                        window.update()
                    break
                except Exception as e:
                    status_label.config(text=f"Error: {str(e)}", fg="red")
                    window.update()
                    break

            cap.release()
            cv2.destroyAllWindows()
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")

