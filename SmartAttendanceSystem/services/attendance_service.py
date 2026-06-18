import os
import csv
import logging
from datetime import datetime
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from database.db_manager import DatabaseManager
from utils.helpers import load_settings, get_current_date, get_current_time

class AttendanceService:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def mark_attendance(self, student_id, confidence_score):
        """
        Marks attendance entry or exit for a student based on current time.
        """
        student = self.db.get_student(student_id)
        if not student:
            return False, "Student not found in database.", None

        today = get_current_date()
        now_time = get_current_time()
        
        # Check existing logs today
        record = self.db.get_attendance_record(student_id, today)
        
        # Determine current status based on threshold (default cutoff 08:40 AM)
        settings = load_settings()
        late_threshold_str = settings.get("late_threshold", "08:40:00")
        try:
            threshold = datetime.strptime(late_threshold_str, "%H:%M:%S").time()
            current = datetime.strptime(now_time, "%H:%M:%S").time()
            status = "Present" if current <= threshold else "Late Comer"
        except Exception as e:
            logging.error(f"Error parsing threshold time: {e}")
            status = "Present"

        if record:
            # If logged absent (no entry time yet), overwrite to present/late comer since they arrived
            if record["status"] == "Absent" or not record["entry_time"]:
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """UPDATE Attendance 
                           SET entry_time = ?, status = ?, confidence_score = ? 
                           WHERE student_id = ? AND date = ?""",
                        (now_time, status, confidence_score, student_id, today)
                    )
                    conn.commit()
                details = {
                    "student_id": student_id,
                    "name": student["name"],
                    "date": today,
                    "time": now_time,
                    "status": status,
                    "email": student["email"]
                }
                return True, f"Success: {student['name']} marked {status} (Arrived Late).", details

            # If entry already logged today, check for exit time logging
            try:
                entry_dt = datetime.strptime(record["entry_time"], "%H:%M:%S")
                now_dt = datetime.strptime(now_time, "%H:%M:%S")
                diff_sec = (now_dt - entry_dt).total_seconds()
            except Exception:
                diff_sec = 0

            # If swipe is after 60 seconds of entry, set/update exit time
            if diff_sec >= 60:
                self.db.log_attendance_exit(student_id, today, now_time)
                details = {
                    "student_id": student_id,
                    "name": student["name"],
                    "date": today,
                    "time": now_time,
                    "status": record["status"],
                    "email": student["email"]
                }
                return True, f"Exit Time updated for {student['name']} to {now_time}.", details
            else:
                return False, "Attendance Already Marked", record

        # Fresh new entry log
        success = self.db.log_attendance_entry(student_id, student["name"], today, now_time, status, confidence_score)
        if success:
            details = {
                "student_id": student_id,
                "name": student["name"],
                "date": today,
                "time": now_time,
                "status": status,
                "email": student["email"]
            }
            return True, f"Success: {student['name']} marked {status}.", details
        
        return False, "Database log failed.", None

    def mark_exit(self, student_id):
        """
        Force manual exit marking if called.
        """
        student = self.db.get_student(student_id)
        if not student:
            return False, "Student not found."

        today = get_current_date()
        now_time = get_current_time()

        record = self.db.get_attendance_record(student_id, today)
        if not record:
            return False, f"Cannot log exit: {student['name']} has no entry record today."

        success = self.db.log_attendance_exit(student_id, today, now_time)
        if success:
            return True, f"Exit logged for {student['name']} at {now_time}."
            
        return False, "Database update failed."

    def process_daily_absentees(self):
        """
        Mark all student IDs absent who did not swipe/scan today.
        """
        today = get_current_date()
        count = self.db.bulk_mark_absentees(today)
        return count

    def get_formatted_records(self, search="", status="All", date=None):
        return self.db.get_attendance_history(search, status, date)

    def export_excel(self, file_path, search="", status="All", date=None):
        records = self.get_formatted_records(search, status, date)
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Attendance Report"
        
        # Enable grid lines
        ws.views.sheetView[0].showGridLines = True

        # Styles
        font_title = Font(name='Segoe UI', size=16, bold=True, color="1E3A8A")
        font_header = Font(name='Segoe UI', size=11, bold=True, color="FFFFFF")
        font_body = Font(name='Segoe UI', size=11)
        fill_header = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        fill_row_alt = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")
        
        thin_side = Side(border_style="thin", color="D1D5DB")
        border_cell = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        
        # Headers
        headers = ["ID", "Student ID", "Name", "Department", "Year", "Section", "Date", "Entry Time", "Exit Time", "Status"]
        
        # Add Title Info
        ws.append(["Smart Attendance Monitoring System - Report"])
        ws.merge_cells("A1:J1")
        ws['A1'].font = font_title
        ws['A1'].alignment = Alignment(horizontal="center")
        
        generated_info = f"Generated on: {datetime.now().strftime('%d-%b-%Y %H:%M:%S')}"
        if date:
            generated_info += f" | Filtered Date: {date}"
        ws.append([generated_info])
        ws.merge_cells("A2:J2")
        ws['A2'].font = Font(name='Segoe UI', size=10, italic=True)
        ws['A2'].alignment = Alignment(horizontal="center")
        
        ws.append([]) # Spacer row
        
        # Append Header Row
        ws.append(headers)
        header_row_idx = 4
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=header_row_idx, column=col_idx)
            cell.font = font_header
            cell.fill = fill_header
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border_cell
            
        # Add data rows
        row_idx = 5
        for idx, rec in enumerate(records):
            ws.append([
                idx + 1,
                rec["student_id"],
                rec["name"],
                rec["department"],
                rec["year"],
                rec["section"],
                rec["date"],
                rec["entry_time"] or "-",
                rec["exit_time"] or "-",
                rec["status"]
            ])
            
            # Formatting Row
            is_alt = idx % 2 == 1
            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.font = font_body
                cell.border = border_cell
                
                # Alternate row coloring
                if is_alt:
                    cell.fill = fill_row_alt
                    
                # Center alignments
                if col_idx in [1, 2, 5, 6, 7, 8, 9, 10]:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    
                # Color status tags
                if col_idx == 10:
                    status_text = rec["status"]
                    if status_text == "Present":
                        cell.font = Font(name='Segoe UI', size=11, bold=True, color="16A34A")
                    elif status_text in ["Late", "Late Comer"]:
                        cell.font = Font(name='Segoe UI', size=11, bold=True, color="D97706")
                    elif status_text == "Absent":
                        cell.font = Font(name='Segoe UI', size=11, bold=True, color="DC2626")
            row_idx += 1
            
        # Adjust columns width
        for col in ws.columns:
            max_len = 0
            col_letter = col[0].column_letter
            for cell in col:
                # Avoid calculating merged cell strings
                if cell.row < 4: 
                    continue
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)
            
        wb.save(file_path)
        return True

    def export_csv(self, file_path, search="", status="All", date=None):
        records = self.get_formatted_records(search, status, date)
        
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                # Write header
                writer.writerow(["Student ID", "Name", "Department", "Year", "Section", "Date", "Entry Time", "Exit Time", "Status"])
                
                for rec in records:
                    writer.writerow([
                        rec["student_id"],
                        rec["name"],
                        rec["department"],
                        rec["year"],
                        rec["section"],
                        rec["date"],
                        rec["entry_time"] or "",
                        rec["exit_time"] or "",
                        rec["status"]
                    ])
            return True
        except Exception as e:
            logging.error(f"Error exporting CSV: {e}")
            return False
