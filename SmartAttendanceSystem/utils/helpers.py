import hashlib
import json
import os
from datetime import datetime

SETTINGS_FILE = "database/settings.json"

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def get_current_date():
    return datetime.now().strftime("%Y-%m-%d")

def get_current_time():
    return datetime.now().strftime("%H:%M:%S")

def format_date(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%d-%b-%Y")
    except Exception:
        return date_str

def load_settings():
    default_settings = {
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "sender_email": "",
        "sender_password": "",
        "late_threshold": "08:40:00",
        "enable_email": False
    }
    if not os.path.exists(SETTINGS_FILE):
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w") as f:
            json.dump(default_settings, f, indent=4)
        return default_settings
        
    try:
        with open(SETTINGS_FILE, "r") as f:
            data = json.load(f)
            # Merge keys to ensure compatibility if file is corrupted
            for k, v in default_settings.items():
                if k not in data:
                    data[k] = v
            return data
    except Exception:
        return default_settings

def save_settings(settings):
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w") as f:
            json.dump(settings, f, indent=4)
        return True
    except Exception:
        return False
