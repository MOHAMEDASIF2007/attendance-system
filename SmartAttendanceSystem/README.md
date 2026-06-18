# Smart Attendance Monitoring System Using Facial Recognition

A B.Tech IT Final Year Project - A secure, robust, and modern desktop application to automate student attendance marking using OpenCV-based face recognition, liveness detection (anti-spoofing), automatic entry/late logs, email updates, and interactive analytics.

## Features
- **Admin Panel**: Secure login with SHA-256 hashed password authentication, session state management, and credentials updater.
- **Student Database**: CRUD operations in an embedded SQLite database storing Student ID, Name, Department, Year, Section, Email, Phone, and Image paths.
- **Biometric Capturer**: Automatic webcam face-cropping capture (50-100 snapshots) with dataset management.
- **LBPH Training**: Real-time training progress bar inside the GUI producing a highly optimized Local Binary Patterns Histograms (LBPH) face classifier.
- **Real-Time Recognition & Liveness**:
  - Auto-scans students when they look at the camera.
  - **Blink & Eye verification** via Eye Haar Cascades.
  - **Blur Analysis** (Laplacian Variance) to block photo and video spoof attacks on phone screens/paper.
- **Smart Rules**: Logs entry time, calculates exit times, and distinguishes **Present** vs. **Late** (default threshold: 9:15 AM) or **Absent**.
- **Reports Export**: Generates and filters logs, exporting to Excel (styled via openpyxl) and CSV.
- **Data Analytics**: Interactive dashboard showing today's statistics, pie charts for present/late ratio, bar charts for department percentages, and monthly trend graphs.
- **Email Dispatcher**: Multi-threaded SMTP alerts for marking attendance and sending absentee warnings.

## Tech Stack
- **Python 3.9+**
- **Tkinter & TTK** (Custom Dark-Glass theme)
- **OpenCV** (`opencv-contrib-python`)
- **SQLite3**
- **Matplotlib & Seaborn**
- **Pandas & OpenPyXL**

## Installation
1. Install Python 3.9 or higher (Ensure "Add to PATH" is checked).
2. Clone or extract this project folder.
3. Open a terminal/command prompt in the `SmartAttendanceSystem` folder and run:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application
Launch the application by running:
```bash
python main.py
```

*Default Admin Credentials:*
- **Username**: `admin`
- **Password**: `admin123`
