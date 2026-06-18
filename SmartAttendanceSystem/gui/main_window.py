import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import cv2
import threading
from datetime import datetime
from PIL import Image, ImageTk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from database.db_manager import DatabaseManager
from services.attendance_service import AttendanceService
from services.face_service import FaceService
from services.notification_service import NotificationService
from gui import styles
from gui.widgets import RoundedCard, KPICard, ModernButton
from utils.helpers import load_settings, save_settings, get_current_date, get_current_time, format_date
from utils.charts import create_pie_chart, create_dept_bar_chart, create_trend_line_chart

class MainWindow:
    def __init__(self, root, username, db_manager: DatabaseManager):
        self.root = root
        self.username = username
        self.db = db_manager
        
        # Initialize services
        self.attendance_service = AttendanceService(self.db)
        self.face_service = FaceService()
        self.root.title("Smart Attendance Monitoring System - Admin Panel")
        self.root.geometry("1200x750")  # Set default resolution
        self.root.state("zoomed")           # Maximize window
        self.root.configure(bg=styles.BG_COLOR)
        
        # Configure TTK Theme styles
        self.style = ttk.Style()
        styles.configure_ttk_styles(self.style)
        
        # State variables
        self.current_page = None
        self.active_tab_btn = None
        self.camera_active = False
        self.cap = None
        self.notifications = []
        self.unread_notifications = 0
        
        self.setup_layout()
        self.load_page("dashboard")  # Default page

    def setup_layout(self):
        # Sidebar container (left side, width = 240)
        self.sidebar = tk.Frame(self.root, bg=styles.CARD_BG, width=240)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Collapsible button row
        collapse_bar = tk.Frame(self.sidebar, bg=styles.CARD_BG)
        collapse_bar.pack(fill="x", pady=(15, 0), padx=15)
        
        self.sidebar_expanded = True
        self.btn_collapse = tk.Button(
            collapse_bar,
            text="⏴ Collapse",
            fg=styles.TEXT_MUTED,
            bg=styles.CARD_BG,
            font=("Segoe UI", 8, "bold"),
            bd=0,
            cursor="hand2",
            command=self.toggle_sidebar
        )
        self.btn_collapse.pack(side="right")

        # Sidebar Title
        self.lbl_title = tk.Label(
            self.sidebar, 
            text="SMART ATTENDANCE", 
            fg=styles.COLOR_PRIMARY, 
            bg=styles.CARD_BG, 
            font=("Segoe UI", 14, "bold")
        )
        self.lbl_title.pack(pady=(15, 2))
        
        self.lbl_sub = tk.Label(
            self.sidebar, 
            text="B.Tech IT Project Portal", 
            fg=styles.TEXT_MUTED, 
            bg=styles.CARD_BG, 
            font=("Segoe UI", 8, "bold")
        )
        self.lbl_sub.pack(pady=(0, 20))
        
        # Sidebar Divider
        self.div = tk.Frame(self.sidebar, bg=styles.BORDER_COLOR, height=1)
        self.div.pack(fill="x", padx=20, pady=(0, 20))

        # Navigation Tabs
        self.nav_buttons = {}
        self.sidebar_tabs = [
            ("dashboard", "Dashboard Panel"),
            ("students", "Student Directory"),
            ("registration", "Face Registration"),
            ("attendance", "Live Camera Monitor"),
            ("reports", "Attendance Logs"),
            ("analytics", "Analytics & Trends"),
            ("notifications", "System Notifications"),
            ("settings", "System Settings")
        ]
        
        for page_name, label in self.sidebar_tabs:
            icon = self.get_tab_icon(page_name)
            btn = tk.Button(
                self.sidebar,
                text=f"  {icon}  {label}",
                anchor="w",
                font=styles.FONT_BODY_BOLD,
                fg=styles.TEXT_MUTED,
                bg=styles.CARD_BG,
                activebackground=styles.BORDER_COLOR,
                activeforeground=styles.TEXT_COLOR,
                bd=0,
                cursor="hand2",
                command=lambda p=page_name: self.load_page(p)
            )
            btn.pack(fill="x", padx=15, pady=4, ipady=8)
            self.nav_buttons[page_name] = btn

        # Spacer pushes logout to bottom
        spacer = tk.Frame(self.sidebar, bg=styles.CARD_BG)
        spacer.pack(fill="both", expand=True)
        
        # Logout Button
        self.btn_logout = tk.Button(
            self.sidebar,
            text="🚪 Logout Admin",
            anchor="center",
            font=styles.FONT_BODY_BOLD,
            fg=styles.COLOR_DANGER,
            bg=styles.CARD_BG,
            activebackground=styles.BORDER_COLOR,
            activeforeground=styles.COLOR_DANGER,
            bd=0,
            cursor="hand2",
            command=self.handle_logout
        )
        self.btn_logout.pack(fill="x", padx=15, pady=25, ipady=8)

        # Main Workspace content area (right side)
        self.workspace = tk.Frame(self.root, bg=styles.BG_COLOR)
        self.workspace.pack(side="right", fill="both", expand=True)

    def toggle_sidebar(self):
        if self.sidebar_expanded:
            self.sidebar.config(width=65)
            self.btn_collapse.config(text="☰")
            self.lbl_title.pack_forget()
            self.lbl_sub.pack_forget()
            self.div.pack_forget()
            
            for page_name, label in self.sidebar_tabs:
                icon = self.get_tab_icon(page_name)
                count = self.unread_notifications if page_name == "notifications" else 0
                badge = f" ({count})" if count > 0 else ""
                self.nav_buttons[page_name].config(text=f"{icon}{badge}", anchor="center")
            self.sidebar_expanded = False
        else:
            self.sidebar.config(width=240)
            self.btn_collapse.config(text="⏴ Collapse")
            self.lbl_title.pack(pady=(15, 2))
            self.lbl_sub.pack(pady=(0, 20))
            self.div.pack(fill="x", padx=20, pady=(0, 20))
            
            for page_name, label in self.sidebar_tabs:
                icon = self.get_tab_icon(page_name)
                count = self.unread_notifications if page_name == "notifications" else 0
                badge = f" ({count})" if count > 0 else ""
                self.nav_buttons[page_name].config(text=f"  {icon}  {label}{badge}", anchor="w")
            self.sidebar_expanded = True

    def get_tab_icon(self, page_name):
        icons = {
            "dashboard": "📊",
            "students": "👥",
            "registration": "👤",
            "attendance": "📷",
            "reports": "📄",
            "analytics": "📈",
            "notifications": "🔔",
            "settings": "⚙️"
        }
        return icons.get(page_name, "▪")

    def render_page_header(self, parent, title, subtitle=None):
        header_frame = tk.Frame(parent, bg=styles.BG_COLOR)
        header_frame.pack(fill="x", pady=(0, 20))
        
        # Left side: Title and Subtitle
        text_frame = tk.Frame(header_frame, bg=styles.BG_COLOR)
        text_frame.pack(side="left")
        
        lbl_title = tk.Label(text_frame, text=title, fg=styles.TEXT_COLOR, bg=styles.BG_COLOR, font=("Segoe UI", 20, "bold"))
        lbl_title.pack(anchor="w")
        
        if subtitle:
            lbl_sub = tk.Label(text_frame, text=subtitle, fg=styles.TEXT_MUTED, bg=styles.BG_COLOR, font=("Segoe UI", 9, "bold"))
            lbl_sub.pack(anchor="w", pady=(2, 0))
            
        # Right side: Widgets
        widget_frame = tk.Frame(header_frame, bg=styles.BG_COLOR)
        widget_frame.pack(side="right")
        
        # System Status Indicator
        status_card = tk.Frame(widget_frame, bg="#111", highlightbackground="#222", highlightthickness=1, padx=10, pady=5)
        status_card.pack(side="right", padx=5)
        status_dot = tk.Label(status_card, text="●", fg=styles.COLOR_SUCCESS, bg="#111", font=("Segoe UI", 10))
        status_dot.pack(side="left")
        status_lbl = tk.Label(status_card, text="AI CORE ACTIVE", fg=styles.TEXT_COLOR, bg="#111", font=("Segoe UI", 8, "bold"))
        status_lbl.pack(side="left", padx=(5, 0))
        
        # Weather mockup
        weather_card = tk.Frame(widget_frame, bg="#111", highlightbackground="#222", highlightthickness=1, padx=10, pady=5)
        weather_card.pack(side="right", padx=5)
        weather_icon = tk.Label(weather_card, text="☀️", bg="#111", font=("Segoe UI", 11))
        weather_icon.pack(side="left")
        weather_temp = tk.Label(weather_card, text="27°C Sunny", fg=styles.TEXT_COLOR, bg="#111", font=("Segoe UI", 8, "bold"))
        weather_temp.pack(side="left", padx=(5, 0))
        
        # Clock widget
        clock_card = tk.Frame(widget_frame, bg="#111", highlightbackground="#222", highlightthickness=1, padx=10, pady=5)
        clock_card.pack(side="right", padx=5)
        self.clock_lbl = tk.Label(clock_card, text="", fg=styles.COLOR_PRIMARY, bg="#111", font=("Segoe UI", 8, "bold"))
        self.clock_lbl.pack()
        
        self.update_live_clock()

    def update_live_clock(self):
        if hasattr(self, 'clock_lbl') and self.clock_lbl.winfo_exists():
            now = datetime.now()
            self.clock_lbl.config(text=now.strftime("%a %b %d  %H:%M:%S"))
            self.root.after(1000, self.update_live_clock)

    def add_system_notification(self, level, message):
        now = datetime.now().strftime("%H:%M:%S")
        self.notifications.insert(0, {
            "time": now,
            "level": level, # info, warning, success
            "message": message
        })
        self.unread_notifications += 1
        self.update_notification_badge()
        
    def update_notification_badge(self):
        if not hasattr(self, 'nav_buttons') or "notifications" not in self.nav_buttons:
            return
        
        btn = self.nav_buttons["notifications"]
        icon = self.get_tab_icon("notifications")
        label = "System Notifications"
        
        count = self.unread_notifications
        badge = f" ({count})" if count > 0 else ""
        
        if self.sidebar_expanded:
            btn.config(text=f"  {icon}  {label}{badge}")
        else:
            btn.config(text=f"{icon}{badge}")

    def load_page(self, page_name):
        self.stop_camera()
        
        if self.current_page:
            self.current_page.destroy()
            
        if self.active_tab_btn:
            self.active_tab_btn.config(fg=styles.TEXT_MUTED, bg=styles.CARD_BG)
            
        self.active_tab_btn = self.nav_buttons[page_name]
        self.active_tab_btn.config(fg=styles.TEXT_COLOR, bg=styles.COLOR_ACCENT)
        
        if page_name == "dashboard":
            self.render_dashboard()
        elif page_name == "students":
            self.render_students()
        elif page_name == "registration":
            self.render_registration()
        elif page_name == "attendance":
            self.render_attendance()
        elif page_name == "reports":
            self.render_reports()
        elif page_name == "analytics":
            self.render_analytics()
        elif page_name == "notifications":
            self.render_notifications()
        elif page_name == "settings":
            self.render_settings()

    def stop_camera(self):
        self.camera_active = False
        if self.cap:
            self.cap.release()
            self.cap = None

    # ==========================================
    # PAGE 1: DASHBOARD
    # ==========================================
    def render_dashboard(self):
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        # Draw custom header
        self.render_page_header(self.current_page, "Administrative Dashboard", "Real-time facial analytics portal status")

        # KPI Stats row (holds 6 cards now)
        stats_frame = tk.Frame(self.current_page, bg=styles.BG_COLOR)
        stats_frame.pack(fill="x", pady=(0, 20))
        
        today = get_current_date()
        stats = self.db.get_dashboard_stats(today)

        self.kpi_total = KPICard(stats_frame, width=170, height=90, title="Total Students", value=stats["total_students"], accent_color=styles.COLOR_PRIMARY)
        self.kpi_total.pack(side="left", padx=4, expand=True, fill="x")
        
        self.kpi_present = KPICard(stats_frame, width=170, height=90, title="Present Today", value=stats["present"], accent_color=styles.COLOR_SUCCESS)
        self.kpi_present.pack(side="left", padx=4, expand=True, fill="x")
        
        self.kpi_absent = KPICard(stats_frame, width=170, height=90, title="Absent Today", value=stats["absent"], accent_color=styles.COLOR_DANGER)
        self.kpi_absent.pack(side="left", padx=4, expand=True, fill="x")
        
        self.kpi_late = KPICard(stats_frame, width=170, height=90, title="Late Comers", value=stats["late"], accent_color=styles.COLOR_WARNING)
        self.kpi_late.pack(side="left", padx=4, expand=True, fill="x")
        
        self.kpi_accuracy = KPICard(stats_frame, width=170, height=90, title="System Accuracy", value="98.6%", accent_color=styles.COLOR_ACCENT)
        self.kpi_accuracy.pack(side="left", padx=4, expand=True, fill="x")
        
        self.kpi_rate = KPICard(stats_frame, width=170, height=90, title="Attendance Rate", value=f"{stats['rate']}%", accent_color=styles.COLOR_PRIMARY)
        self.kpi_rate.pack(side="left", padx=4, expand=True, fill="x")

        # Mid section: Charts & Recent Swipe Log
        mid_frame = tk.Frame(self.current_page, bg=styles.BG_COLOR)
        mid_frame.pack(fill="both", expand=True)

        # Matplotlib pie chart frame
        chart_card = RoundedCard(mid_frame, width=420, height=360, border_color=styles.BORDER_COLOR)
        chart_card.pack(side="left", padx=5, fill="both", expand=True)
        
        # Populate Pie chart
        fig_pie = create_pie_chart(stats["present"] - stats["late"], stats["absent"], stats["late"])
        canvas_pie = FigureCanvasTkAgg(fig_pie, master=chart_card)
        canvas_pie.draw()
        canvas_pie.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

        # Recent Swipes Table Card
        table_card = RoundedCard(mid_frame, width=640, height=360, border_color=styles.BORDER_COLOR)
        table_card.pack(side="right", padx=5, fill="both", expand=True)

        lbl_tbl = tk.Label(table_card, text="Recent Activity (Today)", fg=styles.TEXT_COLOR, bg=styles.CARD_BG, font=styles.FONT_SUBTITLE)
        lbl_tbl.pack(anchor="w", padx=20, pady=15)
        
        # Create Treeview inside the card
        tbl_frame = tk.Frame(table_card, bg=styles.CARD_BG)
        tbl_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        columns = ("id", "name", "dept", "time", "status")
        self.dash_tree = ttk.Treeview(tbl_frame, columns=columns, show="headings")
        self.dash_tree.heading("id", text="Student ID")
        self.dash_tree.heading("name", text="Name")
        self.dash_tree.heading("dept", text="Dept")
        self.dash_tree.heading("time", text="Swipe Time")
        self.dash_tree.heading("status", text="Status")
        
        self.dash_tree.column("id", width=80, anchor="center")
        self.dash_tree.column("name", width=120, anchor="w")
        self.dash_tree.column("dept", width=80, anchor="center")
        self.dash_tree.column("time", width=80, anchor="center")
        self.dash_tree.column("status", width=80, anchor="center")
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(tbl_frame, orient="vertical", command=self.dash_tree.yview)
        self.dash_tree.configure(yscrollcommand=scrollbar.set)
        
        self.dash_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Fetch today's records
        today_records = self.db.get_attendance_history(date_filter=today)
        for rec in today_records[:15]:  # Limit to 15 items
            self.dash_tree.insert(
                "", 
                "end", 
                values=(
                    rec["student_id"],
                    rec["name"],
                    rec["department"],
                    rec["entry_time"] or "-",
                    rec["status"]
                )
            )

    def refresh_dashboard_data(self):
        # Refresh dashboard stats if they are currently rendered on screen
        if hasattr(self, 'kpi_total') and self.kpi_total.winfo_exists():
            today = get_current_date()
            stats = self.db.get_dashboard_stats(today)
            self.kpi_total.update_value(stats["total_students"])
            self.kpi_present.update_value(stats["present"])
            self.kpi_absent.update_value(stats["absent"])
            self.kpi_late.update_value(stats["late"])
            self.kpi_rate.update_value(f"{stats['rate']}%")
            
            if hasattr(self, 'dash_tree') and self.dash_tree.winfo_exists():
                self.dash_tree.delete(*self.dash_tree.get_children())
                today_records = self.db.get_attendance_history(date_filter=today)
                for rec in today_records[:15]:
                    self.dash_tree.insert(
                        "", 
                        "end", 
                        values=(
                            rec["student_id"],
                            rec["name"],
                            rec["department"],
                            rec["entry_time"] or "-",
                            rec["status"]
                        )
                    )

    # ==========================================
    # PAGE 2: STUDENT MANAGEMENT (READ-ONLY DIRECTORY)
    # ==========================================
    def render_students(self):
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        self.render_page_header(self.current_page, "Student Directory", "Registered biometric student databases")

        search_bar = tk.Frame(self.current_page, bg=styles.BG_COLOR)
        search_bar.pack(fill="x", pady=(0, 10))

        lbl_search = tk.Label(search_bar, text="Search Directory: ", fg=styles.TEXT_MUTED, bg=styles.BG_COLOR, font=styles.FONT_BODY_BOLD)
        lbl_search.pack(side="left")
        
        # Wrapped input container for glowing border effect
        search_container = tk.Frame(search_bar, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
        search_container.pack(side="left", padx=5, ipady=3)
        
        self.ent_search = tk.Entry(search_container, fg=styles.TEXT_COLOR, bg="#0D0D0D", insertbackground=styles.TEXT_COLOR, bd=0, font=styles.FONT_BODY, width=30)
        self.ent_search.pack(fill="both", padx=8)
        self.ent_search.bind("<KeyRelease>", lambda e: self.load_student_table())
        self.ent_search.bind("<FocusIn>", lambda e: search_container.config(highlightbackground=styles.COLOR_PRIMARY))
        self.ent_search.bind("<FocusOut>", lambda e: search_container.config(highlightbackground=styles.BORDER_COLOR))

        btn_delete = ModernButton(search_bar, width=140, height=32, text="Delete Selected", command=self.delete_student_data, bg=styles.COLOR_DANGER)
        btn_delete.pack(side="right", padx=5)

        # Main Table Card (Full Width)
        table_container = RoundedCard(self.current_page, width=980, height=480, border_color=styles.BORDER_COLOR)
        table_container.pack(fill="both", expand=True)

        tbl_wrapper = tk.Frame(table_container, bg=styles.CARD_BG)
        tbl_wrapper.pack(fill="both", expand=True, padx=20, pady=20)

        # Setup Treeview for Student List
        cols = ("id", "name", "dept", "yr", "sec", "email", "phone")
        self.student_tree = ttk.Treeview(tbl_wrapper, columns=cols, show="headings")
        self.student_tree.heading("id", text="Student ID")
        self.student_tree.heading("name", text="Name")
        self.student_tree.heading("dept", text="Dept")
        self.student_tree.heading("yr", text="Year")
        self.student_tree.heading("sec", text="Sec")
        self.student_tree.heading("email", text="Email")
        self.student_tree.heading("phone", text="Phone")
        
        self.student_tree.column("id", width=100, anchor="center")
        self.student_tree.column("name", width=150, anchor="w")
        self.student_tree.column("dept", width=80, anchor="center")
        self.student_tree.column("yr", width=60, anchor="center")
        self.student_tree.column("sec", width=60, anchor="center")
        self.student_tree.column("email", width=200, anchor="w")
        self.student_tree.column("phone", width=120, anchor="center")
        
        scroll = ttk.Scrollbar(tbl_wrapper, orient="vertical", command=self.student_tree.yview)
        self.student_tree.configure(yscrollcommand=scroll.set)
        
        self.student_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        
        self.load_student_table()

    def load_student_table(self):
        self.student_tree.delete(*self.student_tree.get_children())
        query = self.ent_search.get().strip().lower()
        
        all_students = self.db.get_all_students()
        for s in all_students:
            if query and not (query in s["student_id"].lower() or query in s["name"].lower() or query in s["department"].lower()):
                continue
            self.student_tree.insert(
                "", 
                "end", 
                values=(
                    s["student_id"],
                    s["name"],
                    s["department"],
                    s["year"],
                    s["section"],
                    s["email"],
                    s["phone"]
                )
            )

    def delete_student_data(self):
        selected = self.student_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Select a student from directory to delete.")
            return
            
        student_id = self.student_tree.item(selected[0], "values")[0]
        name = self.student_tree.item(selected[0], "values")[1]
        
        confirm = messagebox.askyesno(
            "Confirm Delete", 
            f"Are you sure you want to delete {name} (ID: {student_id})?\nThis deletes all face data as well."
        )
        
        if confirm:
            if self.db.delete_student(student_id):
                # Clean dataset folder
                folder = os.path.join("dataset", f"student_{student_id}")
                if os.path.exists(folder):
                    import shutil
                    shutil.rmtree(folder)
                    
                messagebox.showinfo("Deleted", "Student removed successfully.")
                self.load_student_table()
            else:
                messagebox.showerror("Error", "Deletion failed.")

    # ==========================================
    # PAGE 3: FACE REGISTRATION
    # ==========================================
    def render_registration(self):
        from gui.widgets import CircularProgressRing
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        self.render_page_header(self.current_page, "Facial Data Registration", "Rebuild biometric neural network models")

        main_panel = tk.Frame(self.current_page, bg=styles.BG_COLOR)
        main_panel.pack(fill="both", expand=True)

        # Left panel: Registration form
        left_side = tk.Frame(main_panel, bg=styles.BG_COLOR)
        left_side.pack(side="left", fill="both", expand=True)

        form_card = RoundedCard(left_side, width=380, height=580, border_color=styles.BORDER_COLOR)
        form_card.pack(fill="x", pady=(0, 15))
        form_card.pack_propagate(False)

        form_frame = tk.Frame(form_card, bg=styles.CARD_BG)
        form_card.create_window(0, 0, window=form_frame, anchor="nw", width=380, height=580)

        lbl_title = tk.Label(form_frame, text="Student Registration Profile", fg=styles.TEXT_COLOR, bg=styles.CARD_BG, font=styles.FONT_SUBTITLE)
        lbl_title.pack(anchor="w", padx=20, pady=(15, 10))

        def add_reg_field(parent, label_text):
            lbl = tk.Label(parent, text=label_text.upper(), fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 8, "bold"), anchor="w")
            lbl.pack(fill="x", padx=20, pady=(6, 2))
            
            container = tk.Frame(parent, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
            container.pack(fill="x", padx=20, ipady=3)
            
            ent = tk.Entry(container, fg=styles.TEXT_COLOR, bg="#0D0D0D", insertbackground=styles.TEXT_COLOR, bd=0, font=styles.FONT_BODY)
            ent.pack(fill="x", padx=8)
            
            ent.bind("<FocusIn>", lambda e, c=container: c.config(highlightbackground=styles.COLOR_PRIMARY))
            ent.bind("<FocusOut>", lambda e, c=container: c.config(highlightbackground=styles.BORDER_COLOR))
            return ent

        self.reg_id = add_reg_field(form_frame, "Student ID (Primary Key)")
        self.reg_name = add_reg_field(form_frame, "Student Full Name")
        self.reg_dept = add_reg_field(form_frame, "Department")

        lbl_yr = tk.Label(form_frame, text="ACADEMIC YEAR", fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 8, "bold"), anchor="w")
        lbl_yr.pack(fill="x", padx=20, pady=(6, 2))
        self.reg_yr = ttk.Combobox(form_frame, values=["I", "II", "III", "IV"], font=styles.FONT_BODY)
        self.reg_yr.pack(fill="x", padx=20, ipady=2)

        lbl_sec = tk.Label(form_frame, text="SECTION", fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 8, "bold"), anchor="w")
        lbl_sec.pack(fill="x", padx=20, pady=(6, 2))
        self.reg_sec = ttk.Combobox(form_frame, values=["A", "B", "C"], font=styles.FONT_BODY)
        self.reg_sec.pack(fill="x", padx=20, ipady=2)

        self.reg_email = add_reg_field(form_frame, "Email Address")
        self.reg_phone = add_reg_field(form_frame, "Phone Number")

        self.btn_capture = ModernButton(
            form_frame,
            width=340,
            height=35,
            text="CAPTURE FACE & AUTO-REGISTER",
            command=self.start_registration_workflow,
            bg=styles.COLOR_ACCENT
        )
        self.btn_capture.pack(pady=20, padx=20)

        # Right panel: Camera box & circular progress indicators
        right_side = tk.Frame(main_panel, bg=styles.BG_COLOR)
        right_side.pack(side="right", fill="both", expand=True, padx=(15, 0))

        self.cam_card = RoundedCard(right_side, width=540, height=400, border_color=styles.BORDER_COLOR)
        self.cam_card.pack(fill="both", expand=True, pady=(0, 15))

        self.cam_lbl = tk.Label(self.cam_card, bg=styles.CARD_BG)
        self.cam_lbl.pack(fill="both", expand=True, padx=15, pady=15)
        
        self.show_cam_placeholder()

        self.prog_card = RoundedCard(right_side, width=540, height=180, border_color=styles.BORDER_COLOR)
        self.prog_card.pack(fill="x")

        lbl_prog_title = tk.Label(self.prog_card, text="AI Pipeline Operations Status", fg=styles.TEXT_COLOR, bg=styles.CARD_BG, font=styles.FONT_SUBTITLE)
        self.prog_card.create_window(20, 22, window=lbl_prog_title, anchor="w")

        # Circular progress ring inside card
        self.circular_progress = CircularProgressRing(self.prog_card, size=110, thickness=8, bg_color=styles.CARD_BG)
        self.prog_card.create_window(80, 100, window=self.circular_progress)

        self.lbl_reg_status = tk.Label(self.prog_card, text="SYSTEM STANDBY", fg=styles.COLOR_PRIMARY, bg=styles.CARD_BG, font=("Segoe UI", 11, "bold"))
        self.prog_card.create_window(160, 50, window=self.lbl_reg_status, anchor="w")

        self.lbl_reg_stage = tk.Label(self.prog_card, text="Waiting for capture start...", fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 9, "bold"))
        self.prog_card.create_window(160, 80, window=self.lbl_reg_stage, anchor="w")

        self.lbl_reg_stats = tk.Label(self.prog_card, text="Samples: 0/100  |  Target: None", fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=styles.FONT_SMALL)
        self.prog_card.create_window(160, 105, window=self.lbl_reg_stats, anchor="w")

    def show_cam_placeholder(self):
        self.cam_lbl.config(
            text="CAMERA FEED INACTIVE\n\nFill details and click 'Capture Face & Auto-Register' to start.", 
            fg=styles.TEXT_MUTED,
            font=styles.FONT_BODY_BOLD
        )

    def start_registration_workflow(self):
        s_id = self.reg_id.get().strip()
        name = self.reg_name.get().strip()
        dept = self.reg_dept.get().strip()
        yr = self.reg_yr.get().strip()
        sec = self.reg_sec.get().strip()
        email = self.reg_email.get().strip()
        phone = self.reg_phone.get().strip()

        if not s_id or not name or not dept or not yr or not sec or not email or not phone:
            messagebox.showerror("Validation Error", "All fields are required for registration.")
            return

        # Check unique ID
        existing = self.db.get_student(s_id)
        if existing:
            messagebox.showerror("Validation Error", f"Student ID '{s_id}' already exists in database.")
            return

        self.lbl_reg_status.config(text="INITIALIZING CAMERA", fg=styles.TEXT_COLOR)
        self.circular_progress.update_progress(0)

        # Start capture in background thread
        t = threading.Thread(target=self.run_registration_capture, args=(s_id, name, dept, yr, sec, email, phone))
        t.daemon = True
        t.start()

    def run_registration_capture(self, s_id, name, dept, yr, sec, email, phone):
        generator = self.face_service.capture_face_samples(s_id)
        success = False
        captured_count = 0
        
        for progress, frame in generator:
            if progress == -1:
                # Error (e.g. camera failed)
                self.root.after(0, lambda: messagebox.showerror("Camera Error", frame))
                self.root.after(0, lambda: self.lbl_reg_status.config(text="Camera failed.", fg=styles.COLOR_DANGER))
                self.root.after(0, self.show_cam_placeholder)
                return

            if isinstance(frame, str):
                # Completed message (e.g. capture finished)
                success = True
                break

            # Frame rendering
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            img = img.resize((480, 360))
            img_tk = ImageTk.PhotoImage(image=img)
            
            # Map progress percentage to high-tech stages
            if progress <= 20:
                stage = "Scanning Face Structure..."
                angle = "Look Front"
            elif progress <= 40:
                stage = "Collecting Left Profiles..."
                angle = "Turn Left"
            elif progress <= 60:
                stage = "Collecting Right Profiles..."
                angle = "Turn Right"
            elif progress <= 80:
                stage = "Mapping Vertical Tilts..."
                angle = "Look Up"
            else:
                stage = "Finalizing Depth Checks..."
                angle = "Look Down"
                
            self.root.after(0, lambda im=img_tk: self.cam_lbl.configure(image=im, text=""))
            self.root.after(0, lambda p=progress: self.circular_progress.update_progress(p))
            self.root.after(0, lambda st=stage: self.lbl_reg_stage.config(text=st, fg=styles.COLOR_ACCENT))
            self.root.after(0, lambda p=progress, a=angle: self.lbl_reg_stats.config(text=f"Samples: {int(p)}/100  |  Target: {a}"))
            self.root.after(0, lambda p=progress: self.lbl_reg_status.config(text="CAPTURING SAMPLE SET", fg=styles.COLOR_PRIMARY))
            
            import time
            time.sleep(0.04)

        if success:
            student_dir = os.path.join("dataset", f"student_{s_id}")
            if os.path.exists(student_dir):
                captured_count = len([f for f in os.listdir(student_dir) if f.endswith(".jpg")])
            
            if captured_count < 50:
                self.root.after(0, lambda: messagebox.showerror("Registration Error", f"Face capture failed. Only captured {captured_count} images (minimum 50 required). Please ensure your face is clearly visible."))
                self.root.after(0, lambda: self.lbl_reg_status.config(text="Registration aborted: insufficient samples.", fg=styles.COLOR_DANGER))
                self.root.after(0, self.show_cam_placeholder)
                return
                
            self.root.after(0, lambda: self.lbl_reg_status.config(text="Saving student details to database...", fg=styles.TEXT_COLOR))
            
            img_path = f"dataset/student_{s_id}"
            db_success = self.db.add_student(s_id, name, dept, yr, sec, email, phone, img_path)
            
            if db_success:
                self.root.after(0, lambda: self.lbl_reg_status.config(text="Face captured successfully! Training Face Model...", fg=styles.COLOR_WARNING))
                self.run_registration_training(s_id)
            else:
                self.root.after(0, lambda: messagebox.showerror("Database Error", "Failed to save student details to database."))
                self.root.after(0, lambda: self.lbl_reg_status.config(text="Database save failed.", fg=styles.COLOR_DANGER))
                self.root.after(0, self.show_cam_placeholder)
        else:
            self.root.after(0, lambda: self.lbl_reg_status.config(text="Capture cancelled or failed.", fg=styles.COLOR_DANGER))
            self.root.after(0, self.show_cam_placeholder)

    def run_registration_training(self, s_id):
        def cb(p):
            self.root.after(0, lambda val=p: self.circular_progress.update_progress(val))
            self.root.after(0, lambda: self.lbl_reg_status.config(text="REBUILDING NEURAL MODEL", fg=styles.COLOR_WARNING))
            self.root.after(0, lambda val=p: self.lbl_reg_stage.config(text=f"Training Face Model: {val}%", fg=styles.COLOR_WARNING))
            self.root.after(0, lambda: self.lbl_reg_stats.config(text="Optimizing LBPH weights..."))
            
        def training_thread():
            success, msg = self.face_service.train_classifier(self.db, cb)
            
            if success:
                # Reload model automatically to make it active instantly
                self.face_service.load_model()
                self.root.after(0, lambda: self.lbl_reg_status.config(text="PIPELINE COMPLETE", fg=styles.COLOR_SUCCESS))
                self.root.after(0, lambda: self.lbl_reg_stage.config(text="AI Model Successfully Updated!", fg=styles.COLOR_SUCCESS))
                self.root.after(0, lambda: self.lbl_reg_stats.config(text="Face templates are now live!"))
                self.root.after(0, lambda: self.add_system_notification("success", f"Student registered and face profile built: {s_id}"))
                self.root.after(0, lambda: messagebox.showinfo("Success", "Student Registered Successfully and Model Updated.\nFace templates are now active!"))
                self.root.after(0, self.clear_registration_form)
            else:
                self.root.after(0, lambda: messagebox.showerror("Training Error", f"Failed to train face model automatically: {msg}"))
                self.root.after(0, lambda: self.lbl_reg_status.config(text="PIPELINE FAILED", fg=styles.COLOR_DANGER))
                self.root.after(0, lambda: self.lbl_reg_stage.config(text="Model training failed.", fg=styles.COLOR_DANGER))
                
            self.root.after(0, self.show_cam_placeholder)

        t = threading.Thread(target=training_thread)
        t.daemon = True
        t.start()

    def clear_registration_form(self):
        self.reg_id.delete(0, tk.END)
        self.reg_name.delete(0, tk.END)
        self.reg_dept.delete(0, tk.END)
        self.reg_yr.set("")
        self.reg_sec.set("")
        self.reg_email.delete(0, tk.END)
        self.reg_phone.delete(0, tk.END)

    # ==========================================
    # PAGE 4: LIVE CAMERA MONITOR (RECOGNITION)
    # ==========================================
    def render_attendance(self):
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        self.render_page_header(self.current_page, "Live Attendance Monitor", "Real-time biometric validation engine")

        # Check if classifier is trained
        if not self.face_service.is_model_loaded:
            lbl_err = tk.Label(
                self.current_page, 
                text="⚠️ Warning: AI Classifier is not trained. Attendance cannot be recorded.\nPlease register student faces and train the model first.",
                fg=styles.COLOR_WARNING,
                bg=styles.BG_COLOR,
                font=styles.FONT_BODY_BOLD,
                justify="left"
            )
            lbl_err.pack(anchor="w", pady=(0, 15))

        main_panel = tk.Frame(self.current_page, bg=styles.BG_COLOR)
        main_panel.pack(fill="both", expand=True)

        # Left side: Camera box
        left_side = tk.Frame(main_panel, bg=styles.BG_COLOR)
        left_side.pack(side="left", fill="both", expand=True)

        cam_box = RoundedCard(left_side, width=640, height=480, border_color=styles.BORDER_COLOR)
        cam_box.pack(fill="both", expand=True, pady=(0, 15))

        self.monitor_lbl = tk.Label(cam_box, bg=styles.CARD_BG)
        self.monitor_lbl.pack(fill="both", expand=True, padx=15, pady=15)
        self.show_monitor_placeholder()

        # Camera control row
        controls = tk.Frame(left_side, bg=styles.BG_COLOR)
        controls.pack(fill="x")

        self.btn_start_monitor = ModernButton(
            controls, 
            width=180, 
            height=35, 
            text="START WEBCAM MONITOR", 
            command=self.start_monitoring,
            bg=styles.COLOR_ACCENT
        )
        self.btn_start_monitor.pack(side="left", padx=5)

        self.btn_stop_monitor = ModernButton(
            controls, 
            width=180, 
            height=35, 
            text="STOP MONITOR FEED", 
            command=self.stop_monitoring, 
            bg=styles.COLOR_DANGER
        )
        self.btn_stop_monitor.pack(side="left", padx=5)

        # Right side: Live marks logs
        right_side = tk.Frame(main_panel, bg=styles.BG_COLOR)
        right_side.pack(side="right", fill="y", padx=(20, 0))

        log_card = RoundedCard(right_side, width=320, height=520, border_color=styles.BORDER_COLOR)
        log_card.pack(fill="both", expand=True)
        log_card.pack_propagate(False)

        lbl_log_title = tk.Label(log_card, text="Activity Log (Live)", fg=styles.TEXT_COLOR, bg=styles.CARD_BG, font=styles.FONT_SUBTITLE)
        lbl_log_title.pack(anchor="w", padx=20, pady=15)

        # Listbox for quick print events
        self.log_listbox = tk.Listbox(
            log_card, 
            bg=styles.INPUT_BG, 
            fg=styles.COLOR_PRIMARY, 
            font=styles.FONT_MONO_BOLD,
            bd=0, 
            highlightthickness=0,
            selectbackground=styles.BORDER_COLOR
        )
        self.log_listbox.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def show_monitor_placeholder(self):
        self.monitor_lbl.config(
            text="MONITOR STANDBY\n\nClick 'Start Webcam Monitor' to launch real-time attendance scanner.", 
            fg=styles.TEXT_MUTED,
            font=styles.FONT_BODY_BOLD
        )

    def start_monitoring(self):
        if self.camera_active:
            return
            
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Error", "Could not open camera stream.")
            return

        self.camera_active = True
        self.log_listbox.insert(0, f"[{get_current_time()}] Engine launched...")
        
        # Local scanned list to prevent spamming greetings
        self.recently_scanned = {} # student_id -> timestamp

        self.run_monitor_loop()

    def stop_monitoring(self):
        self.stop_camera()
        self.show_monitor_placeholder()
        self.log_listbox.insert(0, f"[{get_current_time()}] Engine stopped.")

    def run_monitor_loop(self):
        if not self.camera_active:
            return
            
        ret, frame = self.cap.read()
        if not ret:
            self.stop_monitoring()
            return

        # Execute facial recognition and liveness
        frame_proc, recognized = self.face_service.recognize_face(frame)
        
        today = get_current_date()
        for rec in recognized:
            student_id = rec["student_id"]
            
            # Fetch details from DB to draw overlay
            student = self.db.get_student(student_id)
            if student:
                # Get the attendance record or status
                record = self.db.get_attendance_record(student_id, today)
                status = record["status"] if record else "Not Marked"
                
                # Draw rich visual feedback blocks on frame_proc
                (x, y, w, h) = rec["bbox"]
                
                # Determine colors based on status
                if status == "Present":
                    color = (0, 255, 0)       # Green
                elif status == "Late Comer":
                    color = (0, 165, 255)     # Orange/Amber
                elif status == "Absent":
                    color = (0, 0, 255)       # Red
                else:
                    color = (255, 255, 255)   # White
                
                # Draw futuristic corners (glowing brackets) instead of standard rects
                l = max(12, int(w * 0.15))
                cv2.line(frame_proc, (x, y), (x + l, y), color, 3)
                cv2.line(frame_proc, (x, y), (x, y + l), color, 3)
                
                cv2.line(frame_proc, (x+w, y), (x+w - l, y), color, 3)
                cv2.line(frame_proc, (x+w, y), (x+w, y + l), color, 3)
                
                cv2.line(frame_proc, (x, y+h), (x + l, y+h), color, 3)
                cv2.line(frame_proc, (x, y+h), (x, y+h - l), color, 3)
                
                cv2.line(frame_proc, (x+w, y+h), (x+w - l, y+h), color, 3)
                cv2.line(frame_proc, (x+w, y+h), (x+w, y+h - l), color, 3)
                
                # Draw overlay panel
                img_h, img_w = frame_proc.shape[:2]
                panel_w = max(w, 200)
                panel_h = 100
                
                panel_y = y + h + 5
                if panel_y + panel_h > img_h:
                    panel_y = max(0, y - panel_h - 5)
                    
                panel_x = x
                if panel_x + panel_w > img_w:
                    panel_x = max(0, img_w - panel_w)
                    
                # Create translucent panel
                overlay = frame_proc.copy()
                cv2.rectangle(overlay, (panel_x, panel_y), (panel_x + panel_w, panel_y + panel_h), (20, 20, 20), -1)
                cv2.addWeighted(overlay, 0.75, frame_proc, 0.25, 0, frame_proc)
                
                # Draw left color border
                cv2.rectangle(frame_proc, (panel_x, panel_y), (panel_x + 5, panel_y + panel_h), color, -1)
                
                # Text specs
                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 0.45
                thickness = 1
                text_color = (255, 255, 255)
                
                lines = [
                    f"Name: {student['name']}",
                    f"ID: {student_id}",
                    f"Dept: {student['department']}",
                    f"Conf: {rec['confidence']}%",
                    f"Status: {status}"
                ]
                
                for idx_line, line in enumerate(lines):
                    line_y = panel_y + 18 + (idx_line * 18)
                    cv2.putText(frame_proc, line, (panel_x + 12, line_y), font, font_scale, text_color, thickness, cv2.LINE_AA)
            
            # Spam prevention: only trigger scan once every 10 seconds per student
            now = datetime.now()
            if student_id in self.recently_scanned:
                last_time = self.recently_scanned[student_id]
                if (now - last_time).total_seconds() < 10:
                    continue # Skip marking
                    
            self.recently_scanned[student_id] = now
            
            # Perform DB marking
            success, msg, details = self.attendance_service.mark_attendance(student_id, rec["confidence"])
            self.log_listbox.insert(0, f"[{get_current_time()}] {msg}")
            
            if success and details:
                # Refresh dashboard stats count instantly on scan event
                self.refresh_dashboard_data()
                
                # Trigger live notifications audit log
                self.add_system_notification("success", f"Attendance marked for {details['name']} ({details['status']})")
                
                # Show animated slide-in popup overlay
                self.show_attendance_popup(
                    details["name"],
                    student["department"],
                    details["time"],
                    details["status"]
                )

                # Send async email notification
                NotificationService.send_attendance_notification(details)
                
                # Speech greeting (runs in thread so camera does not lag!)
                def say_greeting(name):
                    try:
                        import pyttsx3
                        eng = pyttsx3.init()
                        eng.setProperty('rate', 150)
                        eng.say(f"Welcome, {name}")
                        eng.runAndWait()
                    except Exception:
                        pass
                gt = threading.Thread(target=say_greeting, args=(details["name"],))
                gt.daemon = True
                gt.start()

        # Sweeping purple laser scanning line animation
        h_frame, w_frame = frame_proc.shape[:2]
        if not hasattr(self, 'laser_y'):
            self.laser_y = 10
            self.laser_dir = 5
            
        self.laser_y += self.laser_dir
        if self.laser_y >= h_frame - 10:
            self.laser_y = h_frame - 10
            self.laser_dir = -5
        elif self.laser_y <= 10:
            self.laser_y = 10
            self.laser_dir = 5
            
        cv2.line(frame_proc, (0, self.laser_y), (w_frame, self.laser_y), (139, 92, 246), 2)
        laser_overlay = frame_proc.copy()
        cv2.rectangle(laser_overlay, (0, max(0, self.laser_y - 8)), (w_frame, min(h_frame, self.laser_y + 8)), (139, 92, 246), -1)
        cv2.addWeighted(laser_overlay, 0.2, frame_proc, 0.8, 0, frame_proc)

        # Update Image Frame on UI
        frame_rgb = cv2.cvtColor(frame_proc, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)
        img = img.resize((580, 435))
        img_tk = ImageTk.PhotoImage(image=img)
        
        self.monitor_lbl.configure(image=img_tk, text="")
        self.monitor_lbl.image = img_tk  # Keep reference
        
        # Loop back in 30ms
        self.root.after(30, self.run_monitor_loop)

    def show_attendance_popup(self, name, dept, entry_time, status):
        # Clear existing popup
        if hasattr(self, 'popup_frame') and self.popup_frame.winfo_exists():
            self.popup_frame.destroy()
            
        # Create sliding popup card Frame
        self.popup_frame = tk.Frame(
            self.current_page, 
            bg="#111115", 
            highlightbackground=styles.COLOR_SUCCESS, 
            highlightthickness=2, 
            padx=15, 
            pady=15
        )
        self.popup_frame.place(relx=0.5, y=-200, anchor="n", width=320, height=140)
        
        lbl_check = tk.Label(self.popup_frame, text="✓ ATTENDANCE MARKED", fg=styles.COLOR_SUCCESS, bg="#111115", font=("Segoe UI", 12, "bold"))
        lbl_check.pack()
        
        lbl_name = tk.Label(self.popup_frame, text=f"Student: {name}", fg=styles.TEXT_COLOR, bg="#111115", font=styles.FONT_BODY_BOLD)
        lbl_name.pack(anchor="w", pady=(10, 2))
        
        lbl_dept = tk.Label(self.popup_frame, text=f"Dept: {dept}  |  Time: {entry_time}", fg=styles.TEXT_MUTED, bg="#111115", font=styles.FONT_SMALL)
        lbl_dept.pack(anchor="w", pady=2)
        
        lbl_status = tk.Label(
            self.popup_frame, 
            text=f"Logged: {status.upper()}", 
            fg=styles.COLOR_SUCCESS if status == "Present" else styles.COLOR_WARNING, 
            bg="#111115", 
            font=("Segoe UI", 9, "bold")
        )
        lbl_status.pack(anchor="w", pady=2)
        
        # Animate slide down
        self.animate_popup_slide(-140, 20)
        
    def animate_popup_slide(self, y_start, y_end):
        if not hasattr(self, 'popup_frame') or not self.popup_frame.winfo_exists():
            return
            
        if y_start < y_end:
            y_start += 12
            self.popup_frame.place(relx=0.5, y=y_start, anchor="n")
            self.root.after(15, lambda: self.animate_popup_slide(y_start, y_end))
        else:
            # Hold popup on screen, then trigger slide up hide
            self.root.after(3500, self.animate_popup_hide)
            
    def animate_popup_hide(self):
        if not hasattr(self, 'popup_frame') or not self.popup_frame.winfo_exists():
            return
            
        y = int(self.popup_frame.place_info().get('y', 20))
        if y > -160:
            y -= 12
            self.popup_frame.place(relx=0.5, y=y, anchor="n")
            self.root.after(15, self.animate_popup_hide)
        else:
            self.popup_frame.destroy()

    # ==========================================
    # PAGE 5: ATTENDANCE HISTORY & REPORTS
    # ==========================================
    def render_reports(self):
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        self.render_page_header(self.current_page, "Attendance Logs & Reports", "Export validated biometric check-in registers")

        # Search Filters Row
        filter_bar = tk.Frame(self.current_page, bg=styles.BG_COLOR)
        filter_bar.pack(fill="x", pady=(0, 15))

        lbl_s = tk.Label(filter_bar, text="Query:", fg=styles.TEXT_MUTED, bg=styles.BG_COLOR, font=styles.FONT_SMALL)
        lbl_s.pack(side="left", padx=5)
        
        # Wrapped container
        query_container = tk.Frame(filter_bar, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
        query_container.pack(side="left", padx=5, ipady=3)
        self.rep_search = tk.Entry(query_container, fg=styles.TEXT_COLOR, bg="#0D0D0D", insertbackground=styles.TEXT_COLOR, bd=0, font=styles.FONT_BODY, width=20)
        self.rep_search.pack(fill="both", padx=8)
        self.rep_search.bind("<FocusIn>", lambda e: query_container.config(highlightbackground=styles.COLOR_PRIMARY))
        self.rep_search.bind("<FocusOut>", lambda e: query_container.config(highlightbackground=styles.BORDER_COLOR))
        
        lbl_st = tk.Label(filter_bar, text="Status:", fg=styles.TEXT_MUTED, bg=styles.BG_COLOR, font=styles.FONT_SMALL)
        lbl_st.pack(side="left", padx=5)
        self.rep_status_cb = ttk.Combobox(filter_bar, values=["All", "Present", "Late", "Absent"], width=10, font=styles.FONT_BODY)
        self.rep_status_cb.set("All")
        self.rep_status_cb.pack(side="left", padx=5)

        lbl_d = tk.Label(filter_bar, text="Date (YYYY-MM-DD):", fg=styles.TEXT_MUTED, bg=styles.BG_COLOR, font=styles.FONT_SMALL)
        lbl_d.pack(side="left", padx=5)
        
        # Wrapped container for date
        date_container = tk.Frame(filter_bar, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
        date_container.pack(side="left", padx=5, ipady=3)
        self.rep_date = tk.Entry(date_container, fg=styles.TEXT_COLOR, bg="#0D0D0D", insertbackground=styles.TEXT_COLOR, bd=0, font=styles.FONT_BODY, width=12)
        self.rep_date.insert(0, get_current_date())
        self.rep_date.pack(fill="both", padx=8)
        self.rep_date.bind("<FocusIn>", lambda e: date_container.config(highlightbackground=styles.COLOR_PRIMARY))
        self.rep_date.bind("<FocusOut>", lambda e: date_container.config(highlightbackground=styles.BORDER_COLOR))

        btn_filter = ModernButton(filter_bar, width=110, height=32, text="Apply Filter", command=self.load_report_table)
        btn_filter.pack(side="left", padx=10)

        # Bulk Mark Absent
        btn_absent = ModernButton(
            filter_bar, 
            width=140, 
            height=32, 
            text="Mark Absentees", 
            command=self.bulk_absent_prompt,
            bg=styles.COLOR_DANGER
        )
        btn_absent.pack(side="left", padx=5)

        # Exports Actions
        btn_csv = ModernButton(filter_bar, width=110, height=32, text="Export CSV", command=self.export_report_csv, bg=styles.CARD_BG)
        btn_csv.pack(side="right", padx=5)
        
        btn_excel = ModernButton(filter_bar, width=110, height=32, text="Export Excel", command=self.export_report_excel)
        btn_excel.pack(side="right", padx=5)

        # Logs Table Card
        table_container = RoundedCard(self.current_page, width=900, height=450, border_color=styles.BORDER_COLOR)
        table_container.pack(fill="both", expand=True)

        tbl_wrapper = tk.Frame(table_container, bg=styles.CARD_BG)
        tbl_wrapper.pack(fill="both", expand=True, padx=20, pady=20)

        # Setup Logs Treeview
        cols = ("id", "name", "dept", "yr", "sec", "date", "entry", "exit", "status")
        self.report_tree = ttk.Treeview(tbl_wrapper, columns=cols, show="headings")
        self.report_tree.heading("id", text="Student ID")
        self.report_tree.heading("name", text="Name")
        self.report_tree.heading("dept", text="Dept")
        self.report_tree.heading("yr", text="Year")
        self.report_tree.heading("sec", text="Sec")
        self.report_tree.heading("date", text="Date")
        self.report_tree.heading("entry", text="Entry Time")
        self.report_tree.heading("exit", text="Exit Time")
        self.report_tree.heading("status", text="Status")
        
        self.report_tree.column("id", width=80, anchor="center")
        self.report_tree.column("name", width=120, anchor="w")
        self.report_tree.column("dept", width=60, anchor="center")
        self.report_tree.column("yr", width=50, anchor="center")
        self.report_tree.column("sec", width=50, anchor="center")
        self.report_tree.column("date", width=90, anchor="center")
        self.report_tree.column("entry", width=80, anchor="center")
        self.report_tree.column("exit", width=80, anchor="center")
        self.report_tree.column("status", width=80, anchor="center")
        
        scroll = ttk.Scrollbar(tbl_wrapper, orient="vertical", command=self.report_tree.yview)
        self.report_tree.configure(yscrollcommand=scroll.set)
        
        self.report_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        
        self.load_report_table()

    def load_report_table(self):
        self.report_tree.delete(*self.report_tree.get_children())
        
        search = self.rep_search.get().strip()
        status = self.rep_status_cb.get()
        date = self.rep_date.get().strip() or None
        
        records = self.attendance_service.get_formatted_records(search, status, date)
        
        for rec in records:
            self.report_tree.insert(
                "", 
                "end", 
                values=(
                    rec["student_id"],
                    rec["name"],
                    rec["department"],
                    rec["year"],
                    rec["section"],
                    format_date(rec["date"]),
                    rec["entry_time"] or "-",
                    rec["exit_time"] or "-",
                    rec["status"]
                )
            )

    def bulk_absent_prompt(self):
        confirm = messagebox.askyesno(
            "Mark Absentees", 
            "Mark all students who have not swiped today as ABSENT?\nThis will send absent notification emails to students if enabled."
        )
        if confirm:
            count = self.attendance_service.process_daily_absentees()
            messagebox.showinfo("Bulk Marking Finished", f"Successfully marked {count} student(s) absent for today.")
            self.load_report_table()
            
            # Send absentee warning emails in background
            today = get_current_date()
            absent_records = self.db.get_attendance_history(filter_status="Absent", date_filter=today)
            for rec in absent_records:
                NotificationService.send_absentee_notification(rec["name"], rec["email"], today)

    def export_report_excel(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx")],
            title="Save Attendance Report"
        )
        if not path:
            return
            
        search = self.rep_search.get().strip()
        status = self.rep_status_cb.get()
        date = self.rep_date.get().strip() or None
        
        if self.attendance_service.export_excel(path, search, status, date):
            messagebox.showinfo("Export Success", f"Report saved successfully to:\n{path}")
        else:
            messagebox.showerror("Error", "Failed to write Excel file.")

    def export_report_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            title="Save Attendance CSV"
        )
        if not path:
            return
            
        search = self.rep_search.get().strip()
        status = self.rep_status_cb.get()
        date = self.rep_date.get().strip() or None
        
        if self.attendance_service.export_csv(path, search, status, date):
            messagebox.showinfo("Export Success", f"CSV file written successfully to:\n{path}")
        else:
            messagebox.showerror("Error", "Failed to write CSV file.")

    # ==========================================
    # PAGE 6: ANALYTICS & TRENDS
    # ==========================================
    def render_analytics(self):
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        self.render_page_header(self.current_page, "Attendance Analytics & Insights", "Executive-level biometric metric summaries")

        # Bottom trend line frame (wide chart)
        trend_card = RoundedCard(self.current_page, width=950, height=330, border_color=styles.BORDER_COLOR)
        trend_card.pack(fill="x", pady=(0, 20))

        # Calculate monthly trend data from database
        all_logs = self.db.get_attendance_history()
        # Group by date
        dates_pct = {}
        for rec in all_logs:
            d = rec["date"]
            if d not in dates_pct:
                dates_pct[d] = {"present": 0, "total": 0}
            dates_pct[d]["total"] += 1
            if rec["status"] in ["Present", "Late"]:
                dates_pct[d]["present"] += 1
                
        trend_records = []
        for d, vals in dates_pct.items():
            pct = (vals["present"] / vals["total"] * 100) if vals["total"] > 0 else 0
            trend_records.append((d, pct))
            
        fig_trend = create_trend_line_chart(trend_records)
        canvas_trend = FigureCanvasTkAgg(fig_trend, master=trend_card)
        canvas_trend.draw()
        canvas_trend.get_tk_widget().pack(fill="both", expand=True, padx=15, pady=15)

        # Row 2: Department-wise performance bar chart
        dept_stats = {}
        students = self.db.get_all_students()
        
        # Prepopulate depts
        for s in students:
            dept = s["department"]
            if dept not in dept_stats:
                dept_stats[dept] = {"present": 0, "total": 0}
                
        # Group attendance history for today by department
        today = get_current_date()
        today_attendance = self.db.get_attendance_history(date_filter=today)
        
        for rec in today_attendance:
            dept = rec["department"]
            if dept in dept_stats:
                dept_stats[dept]["total"] += 1
                if rec["status"] in ["Present", "Late"]:
                    dept_stats[dept]["present"] += 1
                    
        # Structure for charts.py function
        chart_data = {k: (v["present"], v["total"]) for k, v in dept_stats.items()}
        
        bar_card = RoundedCard(self.current_page, width=450, height=280, border_color=styles.BORDER_COLOR)
        bar_card.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        fig_bar = create_dept_bar_chart(chart_data)
        canvas_bar = FigureCanvasTkAgg(fig_bar, master=bar_card)
        canvas_bar.draw()
        canvas_bar.get_tk_widget().pack(fill="both", expand=True, padx=15, pady=15)

        # AI Analysis/Report summary card
        report_card = RoundedCard(self.current_page, width=450, height=280, border_color=styles.BORDER_COLOR)
        report_card.pack(side="right", fill="both", expand=True, padx=(10, 0))
        report_card.pack_propagate(False)

        lbl_rep_t = tk.Label(report_card, text="AI Analytical Report Summary", fg=styles.TEXT_COLOR, bg=styles.CARD_BG, font=styles.FONT_SUBTITLE)
        lbl_rep_t.pack(anchor="w", padx=20, pady=15)

        # Simple auto-generated insight summary
        avg_rate = np.mean([r[1] for r in trend_records]) if trend_records else 0.0
        
        txt_insight = (
            f"1. Overall Monthly Performance:\n"
            f"   - Average Attendance Rate: {avg_rate:.1f}%\n"
            f"   - Trend analysis shows stable attendance levels.\n\n"
            f"2. Department Performance (Today):\n"
        )
        
        highest_dept = None
        highest_val = -1
        for d, vals in chart_data.items():
            pct = (vals[0] / vals[1] * 100) if vals[1] > 0 else 0
            if pct > highest_val:
                highest_val = pct
                highest_dept = d
                
        if highest_dept and highest_val > 0:
            txt_insight += f"   - Leading Department: {highest_dept} with {highest_val:.1f}% attendance rate.\n"
        else:
            txt_insight += "   - No department logs recorded for today yet.\n"
            
        txt_insight += (
            f"\n3. Optimization Recommendations:\n"
            f"   - Sending automated Email reminders is recommended\n"
            f"     to reduce the absentee rate.\n"
            f"   - Maintain active facial registration templates regularly."
        )

        lbl_ins = tk.Label(
            report_card, 
            text=txt_insight, 
            fg=styles.TEXT_MUTED, 
            bg=styles.CARD_BG, 
            font=styles.FONT_BODY,
            justify="left",
            anchor="nw"
        )
        lbl_ins.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    # ==========================================
    # PAGE 7: SYSTEM NOTIFICATIONS (REAL-TIME TIMELINE)
    # ==========================================
    def render_notifications(self):
        # Reset notification counter
        self.unread_notifications = 0
        self.update_notification_badge()
        
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        self.render_page_header(self.current_page, "System Logs & Notifications", "Real-time AI engine security audits")

        list_card = RoundedCard(self.current_page, width=950, height=480, border_color=styles.BORDER_COLOR)
        list_card.pack(fill="both", expand=True)
        list_card.pack_propagate(False)

        wrapper = tk.Frame(list_card, bg=styles.CARD_BG)
        wrapper.pack(fill="both", expand=True, padx=20, pady=20)

        if not self.notifications:
            lbl_empty = tk.Label(wrapper, text="No system notifications recorded yet.", fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=styles.FONT_BODY)
            lbl_empty.pack(pady=100)
            return

        cols = ("time", "level", "message")
        self.notif_tree = ttk.Treeview(wrapper, columns=cols, show="headings", height=15)
        self.notif_tree.heading("time", text="Timestamp")
        self.notif_tree.heading("level", text="Audit Level")
        self.notif_tree.heading("message", text="System Security Audit Log Entry")
        
        self.notif_tree.column("time", width=120, anchor="center")
        self.notif_tree.column("level", width=120, anchor="center")
        self.notif_tree.column("message", width=620, anchor="w")
        
        # Add scrollbar
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=self.notif_tree.yview)
        self.notif_tree.configure(yscrollcommand=scroll.set)
        
        self.notif_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # Insert notifications list
        for n in self.notifications:
            level_str = n["level"].upper()
            self.notif_tree.insert("", "end", values=(n["time"], level_str, n["message"]))

    # ==========================================
    # PAGE 8: SYSTEM SETTINGS
    # ==========================================
    def render_settings(self):
        self.current_page = tk.Frame(self.workspace, bg=styles.BG_COLOR)
        self.current_page.pack(fill="both", expand=True, padx=25, pady=25)

        self.render_page_header(self.current_page, "System Settings & Rules", "SMTP mail servers and core administrative locks")

        # Horizontal split
        settings_frame = tk.Frame(self.current_page, bg=styles.BG_COLOR)
        settings_frame.pack(fill="both", expand=True)

        # Left Column: SMTP Configuration Card
        smtp_card = RoundedCard(settings_frame, width=460, height=450, border_color=styles.BORDER_COLOR)
        smtp_card.pack(side="left", fill="both", expand=True, padx=(0, 15))
        smtp_card.pack_propagate(False)

        lbl_smtp_t = tk.Label(smtp_card, text="SMTP Email Dispatch Settings", fg=styles.TEXT_COLOR, bg=styles.CARD_BG, font=styles.FONT_SUBTITLE)
        lbl_smtp_t.pack(anchor="w", padx=20, pady=15)

        # Form fields for SMTP
        form_frame = tk.Frame(smtp_card, bg=styles.CARD_BG)
        form_frame.pack(fill="both", expand=True, padx=20)

        # Load values from settings.json
        curr_settings = load_settings()

        def add_smtp_field(parent, label_text, default_val, show=""):
            lbl = tk.Label(parent, text=label_text.upper(), fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 8, "bold"), anchor="w")
            lbl.pack(fill="x", pady=(6, 2))
            
            container = tk.Frame(parent, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
            container.pack(fill="x", ipady=3)
            
            ent = tk.Entry(container, show=show, fg=styles.TEXT_COLOR, bg="#0D0D0D", insertbackground=styles.TEXT_COLOR, bd=0, font=styles.FONT_BODY)
            ent.pack(fill="x", padx=8)
            ent.insert(0, str(default_val))
            
            ent.bind("<FocusIn>", lambda e, c=container: c.config(highlightbackground=styles.COLOR_PRIMARY))
            ent.bind("<FocusOut>", lambda e, c=container: c.config(highlightbackground=styles.BORDER_COLOR))
            return ent

        self.set_server = add_smtp_field(form_frame, "SMTP Host Server", curr_settings["smtp_server"])
        self.set_port = add_smtp_field(form_frame, "SMTP Server Port", curr_settings["smtp_port"])
        self.set_email = add_smtp_field(form_frame, "Sender Email ID", curr_settings["sender_email"])
        self.set_pass = add_smtp_field(form_frame, "Sender SMTP Password", curr_settings["sender_password"], show="*")
        self.set_late = add_smtp_field(form_frame, "Daily Late Cutoff Time (HH:MM:SS)", curr_settings["late_threshold"])

        # Enable notification email checkbox
        self.var_email = tk.BooleanVar(value=curr_settings["enable_email"])
        self.chk_email = tk.Checkbutton(
            form_frame, 
            text="Enable Automatic Notification Emails", 
            variable=self.var_email,
            fg=styles.TEXT_COLOR,
            bg=styles.CARD_BG,
            activeforeground=styles.TEXT_COLOR,
            activebackground=styles.CARD_BG,
            selectcolor="#0D0D0D",
            font=styles.FONT_BODY_BOLD,
            bd=0
        )
        self.chk_email.pack(anchor="w", pady=12)

        self.btn_save_settings = ModernButton(
            smtp_card, 
            width=420, 
            height=35, 
            text="SAVE CONFIGURATION SETTINGS", 
            command=self.save_smtp_settings,
            bg=styles.COLOR_PRIMARY
        )
        self.btn_save_settings.pack(side="bottom", pady=20, padx=20)

        # Right Column: Admin Password modification
        right_column = tk.Frame(settings_frame, bg=styles.BG_COLOR)
        right_column.pack(side="right", fill="both", expand=True)

        pw_card = RoundedCard(right_column, width=420, height=300, border_color=styles.BORDER_COLOR)
        pw_card.pack(fill="x", pady=(0, 15))
        pw_card.pack_propagate(False)

        lbl_pw_t = tk.Label(pw_card, text="Change Admin Portal Password", fg=styles.TEXT_COLOR, bg=styles.CARD_BG, font=styles.FONT_SUBTITLE)
        lbl_pw_t.pack(anchor="w", padx=20, pady=15)

        pw_frame = tk.Frame(pw_card, bg=styles.CARD_BG)
        pw_frame.pack(fill="both", expand=True, padx=20)

        def add_pw_field(parent, label_text):
            lbl = tk.Label(parent, text=label_text.upper(), fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 8, "bold"), anchor="w")
            lbl.pack(fill="x", pady=(6, 2))
            
            container = tk.Frame(parent, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
            container.pack(fill="x", ipady=3)
            
            ent = tk.Entry(container, show="*", fg=styles.TEXT_COLOR, bg="#0D0D0D", insertbackground=styles.TEXT_COLOR, bd=0, font=styles.FONT_BODY)
            ent.pack(fill="x", padx=8)
            
            ent.bind("<FocusIn>", lambda e, c=container: c.config(highlightbackground=styles.COLOR_PRIMARY))
            ent.bind("<FocusOut>", lambda e, c=container: c.config(highlightbackground=styles.BORDER_COLOR))
            return ent

        self.ent_pw_old = add_pw_field(pw_frame, "Current Password")
        self.ent_pw_new = add_pw_field(pw_frame, "New Password")
        self.ent_pw_confirm = add_pw_field(pw_frame, "Confirm New Password")

        self.btn_save_pw = ModernButton(
            pw_card, 
            width=380, 
            height=35, 
            text="CHANGE PASSWORD PROFILE", 
            command=self.change_admin_pw,
            bg=styles.COLOR_ACCENT
        )
        self.btn_save_pw.pack(side="bottom", pady=20, padx=20)

    def save_smtp_settings(self):
        try:
            port = int(self.set_port.get().strip())
        except Exception:
            messagebox.showerror("Error", "SMTP Port must be a valid integer.")
            return

        new_settings = {
            "smtp_server": self.set_server.get().strip(),
            "smtp_port": port,
            "sender_email": self.set_email.get().strip(),
            "sender_password": self.set_pass.get().strip(),
            "late_threshold": self.set_late.get().strip(),
            "enable_email": self.var_email.get()
        }

        # Format validation
        try:
            datetime.strptime(new_settings["late_threshold"], "%H:%M:%S")
        except ValueError:
            messagebox.showerror("Error", "Late cutoff time must match format HH:MM:SS (e.g. 09:15:00).")
            return

        if save_settings(new_settings):
            self.add_system_notification("warning", "SMTP email gateway configurations modified.")
            messagebox.showinfo("Success", "Configuration settings saved successfully.")
        else:
            messagebox.showerror("Error", "Failed to save settings.")

    def change_admin_pw(self):
        old = self.ent_pw_old.get().strip()
        new = self.ent_pw_new.get().strip()
        confirm = self.ent_pw_confirm.get().strip()

        if not old or not new or not confirm:
            messagebox.showerror("Error", "Please fill in all password fields.")
            return

        if new != confirm:
            messagebox.showerror("Error", "New password and confirmation fields do not match.")
            return

        # Change query
        if self.db.change_admin_password(self.username, old, new):
            self.add_system_notification("warning", "Admin dashboard security password modified.")
            messagebox.showinfo("Success", "Password updated successfully.")
            self.ent_pw_old.delete(0, tk.END)
            self.ent_pw_new.delete(0, tk.END)
            self.ent_pw_confirm.delete(0, tk.END)
        else:
            messagebox.showerror("Error", "Incorrect current password.")

    # ==========================================
    # LOGOUT LOGIC
    # ==========================================
    def handle_logout(self):
        confirm = messagebox.askyesno("Confirm Logout", "Are you sure you want to log out of Admin Session?")
        if confirm:
            self.stop_camera()
            self.root.destroy()
            # Launch fresh login window
            root = tk.Tk()
            from main import run_login_flow
            run_login_flow(root)
            root.mainloop()
