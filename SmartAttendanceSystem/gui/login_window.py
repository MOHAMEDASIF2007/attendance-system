import tkinter as tk
from tkinter import messagebox
import random
from database.db_manager import DatabaseManager
from gui import styles
from gui.widgets import RoundedCard, ModernButton

class LoginWindow:
    def __init__(self, root, db_manager: DatabaseManager, on_success_callback):
        self.root = root
        self.db = db_manager
        self.on_success = on_success_callback
        
        self.root.title("Admin Portal - Smart Attendance")
        # Open in maximized state for an enterprise dashboard feel
        self.root.state("zoomed")
        self.root.configure(bg=styles.BG_COLOR)
        
        self.particles = []
        self.remember_var = tk.BooleanVar(value=False)
        
        self.setup_ui()
        
    def setup_ui(self):
        # 1. Main background canvas for particles
        self.canvas_bg = tk.Canvas(self.root, bg=styles.BG_COLOR, highlightthickness=0)
        self.canvas_bg.pack(fill="both", expand=True)
        
        # 2. Main Glassmorphism Login Card
        card_w = 420
        card_h = 500
        
        self.card_frame = tk.Frame(self.canvas_bg, bg=styles.CARD_BG, padx=30, pady=30)
        
        # Draw decorative glowing top bar on the login card frame
        decor_bar = tk.Frame(self.card_frame, bg=styles.COLOR_ACCENT, height=4)
        decor_bar.pack(fill="x", side="top", pady=(0, 20))
        
        # Abstract Face recognition scan graphic icon on a small canvas
        self.scan_canvas = tk.Canvas(self.card_frame, width=80, height=80, bg=styles.CARD_BG, highlightthickness=0)
        self.scan_canvas.pack(pady=(10, 10))
        self.draw_scan_graphic()
        
        # Header text labels
        lbl_head = tk.Label(
            self.card_frame, 
            text="AI ATTENDANCE SYSTEM", 
            fg=styles.TEXT_COLOR, 
            bg=styles.CARD_BG, 
            font=("Segoe UI", 16, "bold")
        )
        lbl_head.pack()
        
        lbl_sub = tk.Label(
            self.card_frame, 
            text="SECURE ENTERPRISE LOGIN", 
            fg=styles.COLOR_PRIMARY, 
            bg=styles.CARD_BG, 
            font=("Segoe UI", 8, "bold")
        )
        lbl_sub.pack(pady=(0, 25))
        
        # Form Container
        form_frame = tk.Frame(self.card_frame, bg=styles.CARD_BG)
        form_frame.pack(fill="x")
        
        # Username Field
        lbl_user = tk.Label(form_frame, text="ADMIN USERNAME", fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 8, "bold"))
        lbl_user.pack(anchor="w", pady=(5, 3))
        
        self.user_container = tk.Frame(form_frame, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
        self.user_container.pack(fill="x", ipady=5)
        
        self.entry_user = tk.Entry(self.user_container, bd=0, bg="#0D0D0D", fg=styles.TEXT_COLOR, insertbackground=styles.TEXT_COLOR, font=styles.FONT_BODY)
        self.entry_user.pack(fill="x", padx=10)
        self.entry_user.bind("<FocusIn>", lambda e: self.user_container.config(highlightbackground=styles.COLOR_PRIMARY))
        self.entry_user.bind("<FocusOut>", lambda e: self.user_container.config(highlightbackground=styles.BORDER_COLOR))
        
        # Password Field
        lbl_pass = tk.Label(form_frame, text="PORTAL PASSWORD", fg=styles.TEXT_MUTED, bg=styles.CARD_BG, font=("Segoe UI", 8, "bold"))
        lbl_pass.pack(anchor="w", pady=(15, 3))
        
        self.pass_container = tk.Frame(form_frame, bg="#0D0D0D", highlightbackground=styles.BORDER_COLOR, highlightthickness=1)
        self.pass_container.pack(fill="x", ipady=5)
        
        # Password entry field
        self.entry_pass = tk.Entry(self.pass_container, show="*", bd=0, bg="#0D0D0D", fg=styles.TEXT_COLOR, insertbackground=styles.TEXT_COLOR, font=styles.FONT_BODY)
        self.entry_pass.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.entry_pass.bind("<FocusIn>", lambda e: self.pass_container.config(highlightbackground=styles.COLOR_PRIMARY))
        self.entry_pass.bind("<FocusOut>", lambda e: self.pass_container.config(highlightbackground=styles.BORDER_COLOR))
        
        # Eye toggle button
        self.btn_eye = tk.Button(
            self.pass_container,
            text="👁",
            font=("Segoe UI", 10),
            bg="#0D0D0D",
            fg=styles.TEXT_MUTED,
            activebackground="#0D0D0D",
            activeforeground=styles.TEXT_COLOR,
            bd=0,
            cursor="hand2",
            command=self.toggle_password
        )
        self.btn_eye.pack(side="right", padx=10)
        
        # Extra options row (Remember Me)
        options_row = tk.Frame(form_frame, bg=styles.CARD_BG)
        options_row.pack(fill="x", pady=15)
        
        self.chk_remember = tk.Checkbutton(
            options_row,
            text="Remember session details",
            variable=self.remember_var,
            fg=styles.TEXT_MUTED,
            bg=styles.CARD_BG,
            activeforeground=styles.TEXT_COLOR,
            activebackground=styles.CARD_BG,
            selectcolor="#0D0D0D",
            font=styles.FONT_SMALL,
            bd=0
        )
        self.chk_remember.pack(side="left")
        
        # Error Label
        self.lbl_error = tk.Label(
            form_frame, 
            text="", 
            fg=styles.COLOR_DANGER, 
            bg=styles.CARD_BG, 
            font=styles.FONT_SMALL
        )
        self.lbl_error.pack(anchor="w", pady=5)
        
        # Login Button
        self.btn_login = ModernButton(
            form_frame, 
            width=360, 
            height=40, 
            text="AUTHENTICATE SESSION", 
            command=self.handle_login,
            bg=styles.COLOR_ACCENT
        )
        self.btn_login.pack(pady=(5, 10))
        
        # Bind resize configuration and enter key
        self.card_window = self.canvas_bg.create_window(0, 0, window=self.card_frame, width=card_w, height=card_h)
        self.canvas_bg.bind("<Configure>", self.on_resize)
        self.root.bind("<Return>", lambda e: self.handle_login())
        
        # Focus on entry user
        self.entry_user.focus_set()
        
        # Start animations
        self.update_particles()
        self.animate_scan_graphic()

    def draw_scan_graphic(self):
        c = self.scan_canvas
        c.delete("all")
        # Draw a face silhouette / target box
        c.create_rectangle(15, 15, 65, 65, outline="#222222", width=1)
        # Bounding corners
        c.create_line(15, 25, 15, 15, 25, 15, fill=styles.COLOR_ACCENT, width=3)
        c.create_line(55, 15, 65, 15, 65, 25, fill=styles.COLOR_ACCENT, width=3)
        c.create_line(15, 55, 15, 65, 25, 65, fill=styles.COLOR_ACCENT, width=3)
        c.create_line(55, 65, 65, 65, 65, 55, fill=styles.COLOR_ACCENT, width=3)
        # Center scanning target circle
        c.create_oval(30, 30, 50, 50, outline=styles.COLOR_PRIMARY, width=1, dash=(4, 4))
        # Animated scanning line
        self.scan_line_id = c.create_line(10, 20, 70, 20, fill=styles.COLOR_PRIMARY, width=2)

    def animate_scan_graphic(self):
        if not self.scan_canvas.winfo_exists():
            return
        
        c = self.scan_canvas
        y = c.coords(self.scan_line_id)[1]
        
        # Bounce scan line up and down
        if not hasattr(self, 'scan_dir'):
            self.scan_dir = 1.5
            
        y += self.scan_dir
        if y >= 60:
            y = 60
            self.scan_dir = -1.5
        elif y <= 20:
            y = 20
            self.scan_dir = 1.5
            
        c.coords(self.scan_line_id, 10, y, 70, y)
        self.root.after(30, self.animate_scan_graphic)

    def toggle_password(self):
        if self.entry_pass.cget("show") == "*":
            self.entry_pass.config(show="")
            self.btn_eye.config(text="👁‍🗨")
        else:
            self.entry_pass.config(show="*")
            self.btn_eye.config(text="👁")

    def on_resize(self, event):
        # Center the login card frame inside fullscreen canvas
        cx = event.width // 2
        cy = event.height // 2
        self.canvas_bg.coords(self.card_window, cx, cy)

    def update_particles(self):
        if not self.canvas_bg.winfo_exists():
            return
        
        self.canvas_bg.delete("particle")
        self.canvas_bg.delete("connection")
        
        w = self.canvas_bg.winfo_width()
        h = self.canvas_bg.winfo_height()
        
        if w <= 1 or h <= 1:
            self.root.after(30, self.update_particles)
            return

        # Initialize floating particles once
        if not self.particles:
            for _ in range(75):
                self.particles.append({
                    'x': random.randint(0, w),
                    'y': random.randint(0, h),
                    'vx': random.uniform(-0.6, 0.6),
                    'vy': random.uniform(-0.6, 0.6),
                    'r': random.randint(2, 3)
                })

        # Render floating network nodes
        for i, p in enumerate(self.particles):
            p['x'] += p['vx']
            p['y'] += p['vy']
            
            # Keep within viewport boundaries
            if p['x'] < 0 or p['x'] > w:
                p['vx'] *= -1
            if p['y'] < 0 or p['y'] > h:
                p['vy'] *= -1
                
            # Draw particle
            self.canvas_bg.create_oval(
                p['x'] - p['r'], p['y'] - p['r'],
                p['x'] + p['r'], p['y'] + p['r'],
                fill="#2E1B5B", outline="", tags="particle"
            )
            
            # Proximity check: draw node connectors
            for j in range(i + 1, len(self.particles)):
                p2 = self.particles[j]
                dist = ((p['x'] - p2['x'])**2 + (p['y'] - p2['y'])**2)**0.5
                if dist < 120:
                    line_color = "#151025" if dist > 85 else "#231A3F"
                    self.canvas_bg.create_line(
                        p['x'], p['y'], p2['x'], p2['y'], 
                        fill=line_color, width=1, tags="connection"
                    )
                    
        self.root.after(30, self.update_particles)

    def handle_login(self):
        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()
        
        if not username or not password:
            self.lbl_error.config(text="Please fill in all security fields.")
            return

        if self.db.verify_admin(username, password):
            self.lbl_error.config(text="")
            self.root.unbind("<Return>")
            self.on_success(username)
        else:
            self.lbl_error.config(text="Invalid credentials profile matched.")
            self.entry_pass.delete(0, tk.END)
            self.entry_pass.focus_set()
