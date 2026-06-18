# Modern Dark Theme Styles config

# Colors
BG_COLOR = "#0A0A0A"       # Tesla Dark background
CARD_BG = "#161616"        # Glassmorphic card base
INPUT_BG = "#0D0D0D"       # Dark inputs
TEXT_COLOR = "#FFFFFF"     # Text Primary
TEXT_MUTED = "#94A3B8"     # Text Secondary
BORDER_COLOR = "#222222"   # Thin glass border

# Accent Colors
COLOR_PRIMARY = "#3B82F6"  # Primary Blue
COLOR_ACCENT = "#8B5CF6"   # Purple Accent
COLOR_HOVER = "#2563EB"    # Hover Blue
COLOR_SUCCESS = "#22C55E"  # Emerald Green
COLOR_WARNING = "#F59E0B"  # Warning Orange
COLOR_DANGER = "#EF4444"   # Danger Red

# Sidebar
SIDEBAR_BG = "#111827"

# Fonts
FONT_TITLE = ("Segoe UI", 16, "bold")
FONT_SUBTITLE = ("Segoe UI", 12, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BODY_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_MONO = ("Consolas", 9)
FONT_MONO_BOLD = ("Consolas", 10, "bold")

def configure_ttk_styles(style):
    """
    Configures standard ttk widgets styles to match our custom dark-glass system
    """
    # Configure Treeview (Table)
    style.theme_use("clam")
    
    style.configure(
        "Treeview",
        background=CARD_BG,
        fieldbackground=CARD_BG,
        foreground=TEXT_COLOR,
        rowheight=32,
        font=FONT_BODY,
        borderwidth=0
    )
    
    style.map(
        "Treeview",
        background=[('selected', COLOR_PRIMARY)],
        foreground=[('selected', '#FFFFFF')]
    )
    
    style.configure(
        "Treeview.Heading",
        background=SIDEBAR_BG,
        foreground=TEXT_COLOR,
        font=FONT_BODY_BOLD,
        borderwidth=0,
        relief="flat"
    )
    
    style.map(
        "Treeview.Heading",
        background=[('active', COLOR_PRIMARY)]
    )

    # Configure Scrollbars
    style.configure(
        "Vertical.TScrollbar",
        gripcount=0,
        background=BORDER_COLOR,
        troughcolor=BG_COLOR,
        bordercolor=BG_COLOR,
        arrowcolor=TEXT_MUTED,
        relief="flat"
    )
    style.map(
        "Vertical.TScrollbar",
        background=[('active', COLOR_PRIMARY)]
    )
