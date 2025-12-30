"""
Email service module for Project Nexus.
Handles sending email reports.
"""
import os
import smtplib
import configparser
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from tkinter import messagebox
from .ui_components import show_success


config = configparser.ConfigParser()
# Get the parent directory (project root) where config.ini is located
config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.ini")
config.read(config_path)


def get_email_config():
    """Get email configuration from environment variables or config file."""
    sender_email = os.environ.get("SENDER_EMAIL") or config.get("email", "sender_email", fallback="")
    sender_password = os.environ.get("SENDER_PASSWORD") or config.get("email", "sender_password", fallback="")
    recipient_email = os.environ.get("RECIPIENT_EMAIL") or config.get("email", "recipient_email", fallback="")
    return sender_email, sender_password, recipient_email


def validate_email_config():
    """Validate that email configuration is complete."""
    sender_email, sender_password, recipient_email = get_email_config()
    if not all([sender_email, sender_password, recipient_email]):
        messagebox.showerror(
            "Configuration Error",
            "Email configuration is missing. Please check your config.ini file.\n"
            "Required fields:\n"
            "- sender_email\n"
            "- sender_password (use app password for Gmail)\n"
            "- recipient_email"
        )
        return False
    return True


def send_email_with_attachment(recipient_email, subject, body, attachment_path, parent=None):
    """Send an email with an attachment."""
    if not validate_email_config():
        return False
    
    sender_email, sender_password, _ = get_email_config()
    
    try:
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = recipient_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))
        
        if attachment_path and os.path.exists(attachment_path):
            with open(attachment_path, "rb") as f:
                attachment = MIMEApplication(f.read(), _subtype=attachment_path.split('.')[-1])
                attachment.add_header(
                    'Content-Disposition',
                    'attachment',
                    filename=os.path.basename(attachment_path)
                )
                msg.attach(attachment)
        
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        
        if parent:
            show_success(parent, "Email sent successfully!")
        return True
        
    except smtplib.SMTPAuthenticationError:
        messagebox.showerror(
            "Authentication Error",
            "Failed to authenticate with Gmail. Please follow these steps:\n\n"
            "1. Go to your Google Account settings\n"
            "2. Enable 2-Step Verification if not already enabled\n"
            "3. Go to Security → App passwords\n"
            "4. Select 'Mail' and 'Other' (name it 'Project Nexus')\n"
            "5. Copy the 16-character password\n"
            "6. Update your config.ini file with this password\n\n"
            "Note: Do NOT use your regular Gmail password. You must use an App Password."
        )
        return False
    except Exception as e:
        messagebox.showerror("Email Error", f"Failed to send email: {str(e)}")
        return False

