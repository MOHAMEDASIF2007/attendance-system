import sqlite3
import os
import hashlib
import logging

class DatabaseManager:
    def __init__(self, db_path="database/attendance.db"):
        self.db_path = db_path
        # Ensure database directory exists
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
            
        self.initialize_tables()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Access columns by name
        return conn

    def initialize_tables(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create Students Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS Students (
                    student_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    department TEXT,
                    year TEXT,
                    section TEXT,
                    email TEXT,
                    phone TEXT,
                    image_path TEXT
                )
            """)

            # Create Attendance Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS Attendance (
                    attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    student_name TEXT,
                    date TEXT NOT NULL,
                    entry_time TEXT,
                    exit_time TEXT,
                    status TEXT,
                    confidence_score INTEGER,
                    FOREIGN KEY (student_id) REFERENCES Students (student_id) ON DELETE CASCADE
                )
            """)

            # Auto-migrate table for existing databases to support student_name and confidence_score
            try:
                cursor.execute("PRAGMA table_info(Attendance)")
                columns = [row[1] for row in cursor.fetchall()]
                if "student_name" not in columns:
                    cursor.execute("ALTER TABLE Attendance ADD COLUMN student_name TEXT")
                if "confidence_score" not in columns:
                    cursor.execute("ALTER TABLE Attendance ADD COLUMN confidence_score INTEGER")
            except Exception as e:
                logging.error(f"Migration error: {e}")

            # Create Admin Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS Admin (
                    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                )
            """)
            
            # Seed Default Admin (admin / admin123) if none exists
            cursor.execute("SELECT COUNT(*) FROM Admin")
            if cursor.fetchone()[0] == 0:
                default_username = "admin"
                default_password = "admin123"
                hashed_pw = hashlib.sha256(default_password.encode()).hexdigest()
                cursor.execute(
                    "INSERT INTO Admin (username, password_hash) VALUES (?, ?)",
                    (default_username, hashed_pw)
                )
            conn.commit()

    # --- Admin Authentication Queries ---
    def verify_admin(self, username, password):
        hashed_pw = hashlib.sha256(password.encode()).hexdigest()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM Admin WHERE username = ? AND password_hash = ?",
                (username, hashed_pw)
            )
            return cursor.fetchone() is not None

    def change_admin_password(self, username, old_password, new_password):
        if not self.verify_admin(username, old_password):
            return False
        hashed_new_pw = hashlib.sha256(new_password.encode()).hexdigest()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE Admin SET password_hash = ? WHERE username = ?",
                (hashed_new_pw, username)
            )
            conn.commit()
            return True

    # --- Student CRUD Queries ---
    def add_student(self, student_id, name, department, year, section, email, phone, image_path=""):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO Students (student_id, name, department, year, section, email, phone, image_path)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (student_id, name, department, year, section, email, phone, image_path)
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            logging.error(f"Student ID {student_id} already exists.")
            return False

    def update_student(self, student_id, name, department, year, section, email, phone, image_path=None):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if image_path is not None:
                    cursor.execute(
                        """UPDATE Students 
                           SET name=?, department=?, year=?, section=?, email=?, phone=?, image_path=? 
                           WHERE student_id=?""",
                        (name, department, year, section, email, phone, image_path, student_id)
                    )
                else:
                    cursor.execute(
                        """UPDATE Students 
                           SET name=?, department=?, year=?, section=?, email=?, phone=? 
                           WHERE student_id=?""",
                        (name, department, year, section, email, phone, student_id)
                    )
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logging.error(f"Error updating student: {e}")
            return False

    def delete_student(self, student_id):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM Students WHERE student_id = ?", (student_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logging.error(f"Error deleting student: {e}")
            return False

    def get_student(self, student_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM Students WHERE student_id = ?", (student_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_all_students(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM Students ORDER BY student_id ASC")
            return [dict(row) for row in cursor.fetchall()]

    # --- Attendance Queries ---
    def get_attendance_record(self, student_id, date):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM Attendance WHERE student_id = ? AND date = ?",
                (student_id, date)
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def log_attendance_entry(self, student_id, student_name, date, time, status, confidence_score):
        # Insert a new attendance record if it doesn't exist
        existing = self.get_attendance_record(student_id, date)
        if existing:
            return False
            
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO Attendance (student_id, student_name, date, entry_time, exit_time, status, confidence_score)
                   VALUES (?, ?, ?, ?, NULL, ?, ?)""",
                (student_id, student_name, date, time, status, confidence_score)
            )
            conn.commit()
            return True

    def log_attendance_exit(self, student_id, date, time):
        # Update exit time for an existing entry record (always override to latest)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE Attendance 
                   SET exit_time = ? 
                   WHERE student_id = ? AND date = ?""",
                (time, student_id, date)
            )
            conn.commit()
            return cursor.rowcount > 0

    def bulk_mark_absentees(self, date):
        # Find all students who don't have an attendance record for `date`, and log them as "Absent"
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT student_id, name FROM Students 
                WHERE student_id NOT IN (
                    SELECT student_id FROM Attendance WHERE date = ?
                )
            """, (date,))
            absent_students = cursor.fetchall()
            
            for s_id, name in absent_students:
                cursor.execute(
                    """INSERT INTO Attendance (student_id, student_name, date, entry_time, exit_time, status, confidence_score)
                       VALUES (?, ?, ?, NULL, NULL, 'Absent', NULL)""",
                    (s_id, name, date)
                )
            conn.commit()
            return len(absent_students)

    def get_attendance_history(self, search_query="", filter_status="All", date_filter=None):
        query = """
            SELECT a.attendance_id, s.student_id, s.name, s.department, s.year, s.section, 
                   a.date, a.entry_time, a.exit_time, a.status 
            FROM Attendance a
            JOIN Students s ON a.student_id = s.student_id
            WHERE 1=1
        """
        params = []
        
        if search_query:
            query += " AND (s.student_id LIKE ? OR s.name LIKE ? OR s.department LIKE ?)"
            like_val = f"%{search_query}%"
            params.extend([like_val, like_val, like_val])
            
        if filter_status and filter_status != "All":
            query += " AND a.status = ?"
            params.append(filter_status)
            
        if date_filter:
            query += " AND a.date = ?"
            params.append(date_filter)
            
        query += " ORDER BY a.date DESC, a.entry_time DESC"
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_dashboard_stats(self, date):
        stats = {
            "total_students": 0,
            "present": 0,
            "absent": 0,
            "late": 0,
            "rate": 0.0
        }
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Total Registered Students
            cursor.execute("SELECT COUNT(*) FROM Students")
            stats["total_students"] = cursor.fetchone()[0]
            
            if stats["total_students"] == 0:
                return stats
                
            # Present Today (Present + Late Comer)
            cursor.execute("SELECT COUNT(*) FROM Attendance WHERE date = ? AND status IN ('Present', 'Late Comer')", (date,))
            present_today = cursor.fetchone()[0]
            
            # Late Today
            cursor.execute("SELECT COUNT(*) FROM Attendance WHERE date = ? AND status = 'Late Comer'", (date,))
            stats["late"] = cursor.fetchone()[0]
            
            # Absent Today
            cursor.execute("SELECT COUNT(*) FROM Attendance WHERE date = ? AND status = 'Absent'", (date,))
            stats["absent"] = cursor.fetchone()[0]
            
            stats["present"] = present_today
            stats["rate"] = round((present_today / stats["total_students"]) * 100, 1)
            
        return stats
