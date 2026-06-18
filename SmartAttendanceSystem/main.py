import tkinter as tk
import logging
import os
import sys

# Configure project path imports
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from database.db_manager import DatabaseManager
from gui.login_window import LoginWindow
from gui.main_window import MainWindow

def run_login_flow(root):
    # Initialize SQLite database
    db_manager = DatabaseManager()
    
    def on_login_success(username):
        # Clean up login window elements
        for widget in root.winfo_children():
            widget.destroy()
            
        # Launch main dashboard workspace passing session info
        MainWindow(root, username, db_manager)

    # Spawn login portal UI
    LoginWindow(root, db_manager, on_login_success)

def main():
    # Configure application logs
    os.makedirs("database", exist_ok=True)
    logging.basicConfig(
        filename="database/app.log",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    logging.info("Smart Attendance Monitoring System started.")
    
    # Initialize primary Tkinter loop
    root = tk.Tk()
    run_login_flow(root)
    root.mainloop()

if __name__ == "__main__":
    main()
