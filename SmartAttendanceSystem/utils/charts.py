import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from matplotlib.figure import Figure

# Custom Theme Colors
BG_COLOR = "#0A0A0A"      # Ultra Dark Background
CARD_COLOR = "#161616"    # Slate Card Background
TEXT_COLOR = "#FFFFFF"
MUTED_TEXT = "#94A3B8"
ACCENT_BLUE = "#3B82F6"   # Primary Blue
ACCENT_GREEN = "#22C55E"  # Success Green
ACCENT_AMBER = "#F59E0B"  # Warning Orange
ACCENT_RED = "#EF4444"    # Danger Red

def apply_dark_theme(fig, ax):
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(CARD_COLOR)
    
    # Text colors
    ax.title.set_color(TEXT_COLOR)
    ax.xaxis.label.set_color(MUTED_TEXT)
    ax.yaxis.label.set_color(MUTED_TEXT)
    
    # Tick labels
    ax.tick_params(axis='x', colors=MUTED_TEXT)
    ax.tick_params(axis='y', colors=MUTED_TEXT)
    
    # Spines
    for spine in ax.spines.values():
        spine.set_color("#222222")
        
    ax.grid(True, color="#222222", linestyle="--", alpha=0.5)

def create_pie_chart(present, absent, late):
    # Setup Figure and Subplot
    fig = Figure(figsize=(5, 3.5), dpi=100)
    ax = fig.add_subplot(111)
    
    labels = []
    sizes = []
    colors = []
    
    if present > 0:
        labels.append("Present")
        sizes.append(present)
        colors.append(ACCENT_GREEN)
    if late > 0:
        labels.append("Late")
        sizes.append(late)
        colors.append(ACCENT_AMBER)
    if absent > 0:
        labels.append("Absent")
        sizes.append(absent)
        colors.append(ACCENT_RED)
        
    if not sizes:
        labels = ["No Data"]
        sizes = [1]
        colors = [CARD_COLOR]
        
    wedges, texts, autotexts = ax.pie(
        sizes, 
        labels=labels, 
        autopct='%1.1f%%' if sizes != [1] else '',
        startangle=90, 
        colors=colors,
        textprops=dict(color=TEXT_COLOR)
    )
    
    for autotext in autotexts:
        autotext.set_color("#FFFFFF")
        autotext.set_weight("bold")
        
    ax.axis('equal')
    ax.title.set_text("Today's Attendance Ratio")
    
    # Apply theme settings
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.title.set_color(TEXT_COLOR)
    
    return fig

def create_dept_bar_chart(dept_stats):
    """
    dept_stats: dict of {dept_name: (present_count, total_count)}
    """
    fig = Figure(figsize=(5, 3.5), dpi=100)
    ax = fig.add_subplot(111)
    
    departments = list(dept_stats.keys())
    percentages = []
    
    for dept in departments:
        pres, tot = dept_stats[dept]
        pct = (pres / tot * 100) if tot > 0 else 0
        percentages.append(pct)
        
    if not departments:
        departments = ["IT", "CSE", "ECE", "MECH"]
        percentages = [0, 0, 0, 0]
        
    x_pos = np.arange(len(departments))
    
    bars = ax.bar(x_pos, percentages, color=ACCENT_BLUE, width=0.5, edgecolor="#1D4ED8", linewidth=1.2)
    
    # Highlight highest bar
    if percentages and max(percentages) > 0:
        max_idx = percentages.index(max(percentages))
        bars[max_idx].set_color(ACCENT_GREEN)
        
    ax.set_xticks(x_pos)
    ax.set_xticklabels(departments)
    ax.set_ylabel("Attendance %")
    ax.set_ylim(0, 105)
    
    ax.title.set_text("Department-wise Performance")
    apply_dark_theme(fig, ax)
    
    # Value labels on top of bars
    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width()/2., 
            height + 2,
            f'{int(height)}%',
            ha='center', 
            va='bottom', 
            color=TEXT_COLOR, 
            fontsize=8, 
            weight='bold'
        )
        
    return fig

def create_trend_line_chart(trend_records):
    """
    trend_records: list of tuples (date_str, attendance_percentage)
    """
    fig = Figure(figsize=(10, 3.2), dpi=100)
    ax = fig.add_subplot(111)
    
    if not trend_records:
        # Dummy data for preview
        dates = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        rates = [90, 85, 95, 88, 92]
    else:
        # Sort by date
        sorted_records = sorted(trend_records, key=lambda x: x[0])
        dates = [datetime_fmt(r[0]) for r in sorted_records]
        rates = [r[1] for r in sorted_records]
        
    ax.plot(dates, rates, marker='o', color=ACCENT_BLUE, linewidth=2.5, markersize=6, markerfacecolor=ACCENT_GREEN)
    ax.fill_between(dates, rates, color=ACCENT_BLUE, alpha=0.15)
    
    ax.set_ylabel("Attendance Rate %")
    ax.set_ylim(0, 105)
    ax.title.set_text("Monthly Attendance Trend Analysis")
    apply_dark_theme(fig, ax)
    
    return fig

def datetime_fmt(date_str):
    try:
        from datetime import datetime
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%d %b")
    except Exception:
        return date_str
