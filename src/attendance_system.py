# import cv2
# import numpy as np
# from datetime import datetime
# import pandas as pd
# import json
# import os
# from openpyxl import load_workbook

# # Load recognizer and face detector
# recognizer = cv2.face.LBPHFaceRecognizer_create()
# recognizer.read('trainer.yml')
# face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# # Load ID-name mappings
# with open('names.json', 'r') as f:
#     id_to_name = {int(v): k for k, v in json.load(f).items()}

# # Attendance file setup
# attendance_file = "attendance.xlsx"
# if not os.path.exists(attendance_file):
#     df = pd.DataFrame(columns=["Name", "Date", "Time"])
#     df.to_excel(attendance_file, index=False)

# # Start webcam
# cap = cv2.VideoCapture(0)
# recognized = set()

# while True:
#     ret, img = cap.read()
#     if not ret:
#         break

#     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#     faces = face_cascade.detectMultiScale(gray, 1.2, 5)

#     for (x, y, w, h) in faces:
#         id_, confidence = recognizer.predict(gray[y:y+h, x:x+w])
#         name = id_to_name.get(id_, "Unknown")

#         if confidence < 60:
#             if name not in recognized:
#                 recognized.add(name)
#                 print(f"{name} marked present ✅")

#                 timestamp = datetime.now()
#                 df = pd.DataFrame({
#                     "Name": [name],
#                     "Date": [timestamp.strftime("%Y-%m-%d")],
#                     "Time": [timestamp.strftime("%H:%M:%S")]
#                 })

#                 # Safely append to Excel
#                 book = load_workbook(attendance_file)
#                 sheet = book.active
#                 start_row = sheet.max_row

#                 with pd.ExcelWriter(attendance_file, engine='openpyxl', mode='a', if_sheet_exists='overlay') as writer:
#                     df.to_excel(writer, sheet_name=sheet.title, index=False, header=False, startrow=start_row)

#         else:
#             name = "Unknown"

#         cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
#         cv2.putText(img, name, (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

#     cv2.imshow('Attendance System', img)
#     if cv2.waitKey(1) & 0xFF == 27:  # ESC to quit
#         break

# cap.release()
# cv2.destroyAllWindows()
# print("✅ Attendance session ended.")
import sys
import cv2
import numpy as np
from datetime import datetime
import pandas as pd
import json
import os
import pyttsx3
from openpyxl import load_workbook

# Avoid UnicodeEncodeError on Windows terminal when printing emojis
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')


# Initialize text-to-speech engine
def greet_student(name):
    engine = pyttsx3.init()
    engine.setProperty('rate', 150)  # Set speed
    voices = engine.getProperty('voices')
    engine.setProperty('voice', voices[1].id)  # Change index for different voice
    engine.say(f"Welcome, {name}")
    engine.runAndWait()

# Load recognizer and face detector
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read('trainer.yml')
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# Load ID-name mappings
with open('names.json', 'r') as f:
    id_to_name = {int(v): k for k, v in json.load(f).items()}

# Attendance file setup
attendance_file = "attendance.xlsx"
if not os.path.exists(attendance_file):
    df = pd.DataFrame(columns=["Name", "Date", "Time"])
    df.to_excel(attendance_file, index=False)

# Start webcam
cap = cv2.VideoCapture(0)
recognized = set()

while True:
    ret, img = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.2, 5)

    for (x, y, w, h) in faces:
        id_, confidence = recognizer.predict(gray[y:y+h, x:x+w])
        name = id_to_name.get(id_, "Unknown")

        if confidence < 60:
            if name not in recognized:
                recognized.add(name)
                print(f"{name} marked present ✅")
                greet_student(name)

                timestamp = datetime.now()
                df = pd.DataFrame({
                    "Name": [name],
                    "Date": [timestamp.strftime("%Y-%m-%d")],
                    "Time": [timestamp.strftime("%H:%M:%S")]
                })

                # Safely append to Excel
                book = load_workbook(attendance_file)
                sheet = book.active
                start_row = sheet.max_row

                with pd.ExcelWriter(attendance_file, engine='openpyxl', mode='a', if_sheet_exists='overlay') as writer:
                    df.to_excel(writer, sheet_name=sheet.title, index=False, header=False, startrow=start_row)

        else:
            name = "Unknown"

        cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
        cv2.putText(img, name, (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    cv2.imshow('Attendance System', img)
    if cv2.waitKey(1) & 0xFF == 27:  # ESC to quit
        break

cap.release()
cv2.destroyAllWindows()
print("✅ Attendance session ended.")
