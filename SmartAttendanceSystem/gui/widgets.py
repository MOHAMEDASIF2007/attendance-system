import tkinter as tk
from gui import styles

class RoundedCard(tk.Canvas):
    """
    An enterprise-grade glassmorphic container panel with rounded corners,
    thin reflective borders, and optional soft glow backdrops.
    """
    def __init__(self, parent, width, height, radius=16, bg_color=styles.CARD_BG, border_color=styles.BORDER_COLOR, border_width=1, glow_color="", **kwargs):
        super().__init__(
            parent, 
            width=width, 
            height=height, 
            bg=styles.BG_COLOR, 
            highlightthickness=0, 
            **kwargs
        )
        self.width = width
        self.height = height
        self.radius = radius
        self.bg_color = bg_color
        self.border_color = border_color
        self.border_width = border_width
        self.glow_color = glow_color
        
        self.draw()

    def draw(self):
        self.delete("all")
        r = self.radius
        w = self.width
        h = self.height
        bw = self.border_width
        
        # Coordinates for smooth polygon rounded corners
        x1, y1 = bw, bw
        x2, y2 = w - bw, h - bw
        
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1
        ]
        
        # 1. Glow effect shadow if specified
        if self.glow_color:
            glow_offset = 3
            glow_points = [x + glow_offset for x in points]
            self.create_polygon(
                glow_points,
                fill="",
                smooth=True,
                outline=self.glow_color,
                width=bw + 2
            )
            
        # 2. Main Card Body Background
        self.create_polygon(points, fill=self.bg_color, smooth=True, outline="")
        
        # 3. Reflection Highlight (Top Edge Glass effect)
        self.create_line(x1 + r, y1 + 1, x2 - r, y1 + 1, fill="#2A2A2F", width=1)
        
        # 4. Thin glass border outline
        if self.border_color:
            self.create_polygon(
                points, 
                fill="", 
                smooth=True, 
                outline=self.border_color, 
                width=bw
            )

class KPICard(RoundedCard):
    """
    A futuristic dashboard KPI widget containing accent status bars,
    bold counters, and secondary title labels.
    """
    def __init__(self, parent, width, height, title, value, accent_color=styles.COLOR_PRIMARY):
        super().__init__(parent, width, height, radius=12, glow_color="")
        self.title = title
        self.value = value
        self.accent_color = accent_color
        self.draw_contents()

    def draw_contents(self):
        # Draw status bar (leftmost edge)
        self.create_rectangle(
            0, 0, 6, self.height, 
            fill=self.accent_color, 
            outline=""
        )
        
        # Title text
        self.create_text(
            20, 22, 
            text=self.title.upper(), 
            anchor="w", 
            fill=styles.TEXT_MUTED, 
            font=("Segoe UI", 9, "bold")
        )
        
        # Main Counter value
        self.create_text(
            20, self.height - 28, 
            text=str(self.value), 
            anchor="w", 
            fill=styles.TEXT_COLOR, 
            font=("Segoe UI", 26, "bold")
        )

    def update_value(self, new_value):
        self.value = new_value
        self.draw()
        self.draw_contents()

class ModernButton(tk.Canvas):
    """
    A canvas-based rounded button with sleek hover transitions
    and visual glow border highlights.
    """
    def __init__(self, parent, width, height, text, command=None, bg=styles.COLOR_PRIMARY, fg="#FFFFFF", radius=8):
        super().__init__(
            parent, 
            width=width, 
            height=height, 
            bg=styles.BG_COLOR, 
            highlightthickness=0, 
            cursor="hand2"
        )
        self.width = width
        self.height = height
        self.text = text
        self.command = command
        self.default_bg = bg
        self.fg = fg
        self.radius = radius
        
        self.current_bg = self.default_bg
        self.draw()
        
        self.bind("<Button-1>", self.on_click)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def draw(self):
        self.delete("all")
        r = self.radius
        w = self.width
        h = self.height
        
        x1, y1 = 0, 0
        x2, y2 = w, h
        
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1
        ]
        
        # Shape background
        self.shape_id = self.create_polygon(points, fill=self.current_bg, smooth=True)
        
        # Soft top border reflection line
        self.create_line(x1 + r, y1 + 1, x2 - r, y1 + 1, fill="#FFFFFF", width=1, stipple="gray25" if self.current_bg != styles.CARD_BG else "")
        
        # Inner text label
        self.text_id = self.create_text(
            w/2, h/2, 
            text=self.text, 
            fill=self.fg, 
            font=styles.FONT_BODY_BOLD
        )

    def on_click(self, event):
        if self.command:
            self.command()

    def on_enter(self, event):
        if self.default_bg == styles.COLOR_PRIMARY:
            self.current_bg = styles.COLOR_HOVER
        elif self.default_bg == styles.CARD_BG:
            self.current_bg = styles.BORDER_COLOR
        elif self.default_bg == styles.COLOR_ACCENT:
            self.current_bg = "#7C3AED"  # Darker purple
        else:
            self.current_bg = "#27272A"  # Zinc 800 hover
        self.draw()

    def on_leave(self, event):
        self.current_bg = self.default_bg
        self.draw()

    def configure_text(self, new_text):
        self.text = new_text
        self.draw()

class CircularProgressRing(tk.Canvas):
    """
    A premium dashboard indicator widget that displays sample acquisition and
    training stats as a visual glowing ring.
    """
    def __init__(self, parent, size=150, thickness=12, bg_color=styles.CARD_BG, ring_bg="#222222", ring_fg=styles.COLOR_PRIMARY, **kwargs):
        super().__init__(
            parent, 
            width=size, 
            height=size, 
            bg=bg_color, 
            highlightthickness=0, 
            **kwargs
        )
        self.size = size
        self.thickness = thickness
        self.ring_bg = ring_bg
        self.ring_fg = ring_fg
        self.progress = 0
        self.draw()

    def draw(self):
        self.delete("all")
        margin = self.thickness / 2 + 2
        r_size = self.size - margin
        
        # 1. Background static arc (empty track)
        self.create_arc(
            margin, margin, r_size, r_size, 
            start=0, extent=359, 
            width=self.thickness, 
            outline=self.ring_bg, 
            style="arc"
        )
        
        # 2. Foreground active progress arc (starts from top 90 degrees and moves clockwise)
        extent = -(self.progress / 100.0) * 360
        self.create_arc(
            margin, margin, r_size, r_size, 
            start=90, extent=extent, 
            width=self.thickness, 
            outline=self.ring_fg, 
            style="arc"
        )
        
        # 3. Center percentage text label
        self.create_text(
            self.size / 2, self.size / 2,
            text=f"{int(self.progress)}%",
            fill=styles.TEXT_COLOR,
            font=("Segoe UI", 18, "bold")
        )

    def update_progress(self, val):
        self.progress = max(0, min(100, val))
        self.draw()
