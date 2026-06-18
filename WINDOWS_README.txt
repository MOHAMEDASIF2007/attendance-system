WINDOWS SETUP

1. Install Python 3.10+
2. Install dependencies:
   pip install opencv-contrib-python pandas openpyxl numpy pyttsx3 pillow

3. Run:
   python collect_faces.py
   python trainer_model.py
   python attendance_system.py

Notes:
- Use opencv-contrib-python (not opencv-python) because cv2.face is required.
- Webcam index is 0 for most Windows laptops.
