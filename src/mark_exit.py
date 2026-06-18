# import cv2
# import pandas as pd
# import numpy as np
# from datetime import datetime
# import json
# import os
# from openpyxl import load_workbook

# # Load face recognizer and face detector
# recognizer = cv2.face.LBPHFaceRecognizer_create()
# recognizer.read('trainer.yml')
# face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# # Load names mapping
# with open('names.json', 'r') as f:
#     name_data = json.load(f)
#     id_to_name = {int(v): k for k, v in name_data.items()}
#     name_to_id = {k.lower(): int(v) for k, v in name_data.items()}

# # Excel file setup
# excel_file = "attendance.xlsx"
# if not os.path.exists(excel_file):
#     df = pd.DataFrame(columns=["Name", "Entry Time", "Exit Time"])
#     df.to_excel(excel_file, index=False)
# else:
#     df = pd.read_excel(excel_file)
#     # Ensure 'Exit Time' column exists
#     if "Exit Time" not in df.columns:
#         df["Exit Time"] = pd.NaT  # Add 'Exit Time' column with NaT (Not a Time) as default

# # Get user action
# action = input("Type 'exit' to mark your exit: ").strip().lower()

# if action == 'exit':
#     input_name = input("Enter your name: ").strip()
#     input_name_lower = input_name.lower()

#     if input_name_lower not in name_to_id:
#         print("Name not recognized. Make sure it's registered.")
#         exit()

#     expected_id = name_to_id[input_name_lower]
#     print("Opening camera for face verification...")

#     cap = cv2.VideoCapture(0)
#     match_found = False

#     while True:
#         ret, img = cap.read()
#         if not ret:
#             print("⚠️ Failed to read from camera.")
#             break

#         gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#         faces = face_cascade.detectMultiScale(gray, 1.2, 5)

#         for (x, y, w, h) in faces:
#             id_, confidence = recognizer.predict(gray[y:y+h, x:x+w])
#             cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)

#             if id_ == expected_id and confidence < 60:
#                 cv2.putText(img, input_name, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
#                 print(f"✅ Face match confirmed for {input_name}.")
#                 match_found = True
#                 break
#             else:
#                 cv2.putText(img, "Unknown", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

#         cv2.imshow("Face Verification", img)

#         if cv2.waitKey(1) == 27 or match_found:  # ESC or match found
#             break

#     cap.release()
#     cv2.destroyAllWindows()

#     if match_found:
#         # Update exit time
#         matched_rows = df[df["Name"].str.lower() == input_name_lower]
#         for idx in matched_rows.index:
#             if pd.isna(df.at[idx, "Exit Time"]):
#                 df.at[idx, "Exit Time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#                 print(f"Exit time marked for {input_name}.")
#                 break
#         else:
#             print("⚠️ Exit already marked or entry not found.")

#         # Save back to Excel
#         df.to_excel(excel_file, index=False)
#     else:
#         print("❌ Face not recognized. Exit not recorded.")
# else:
#     print("No action taken.")
import cv2
import pandas as pd
import numpy as np
from datetime import datetime
import json
import os
from openpyxl import load_workbook
# Function to log exit notifications
def log_exit_notification(message):
    print(f"Attendance notification recorded successfully: {message}")

# Load face recognizer and face detector
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read('trainer.yml')
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# Load names mapping
with open('names.json', 'r') as f:
    name_data = json.load(f)
    id_to_name = {int(v): k for k, v in name_data.items()}
    name_to_id = {k.lower(): int(v) for k, v in name_data.items()}

# Excel file setup
excel_file = "attendance.xlsx"
if not os.path.exists(excel_file):
    df = pd.DataFrame(columns=["Name", "Entry Time", "Exit Time"])
    df.to_excel(excel_file, index=False)

# Read the data
df = pd.read_excel(excel_file)

# Ensure "Exit Time" column exists
if 'Exit Time' not in df.columns:
    df['Exit Time'] = pd.NaT  # Add 'Exit Time' column with NaT (Not a Time) if it doesn't exist

# Get user action
action = input("Type 'exit' to mark your exit: ").strip().lower()

if action == 'exit':
    input_name = input("Enter your name: ").strip()
    input_name_lower = input_name.lower()

    if input_name_lower not in name_to_id:
        print("Name not recognized. Make sure it's registered.")
        exit()

    expected_id = name_to_id[input_name_lower]
    print("Opening camera for face verification...")

    cap = cv2.VideoCapture(0)
    match_found = False

    while True:
        ret, img = cap.read()
        if not ret:
            print("⚠️ Failed to read from camera.")
            break

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.2, 5)

        for (x, y, w, h) in faces:
            id_, confidence = recognizer.predict(gray[y:y+h, x:x+w])
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)

            if id_ == expected_id and confidence < 60:
                cv2.putText(img, input_name, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
                print(f"✅ Face match confirmed for {input_name}.")
                match_found = True
                break
            else:
                cv2.putText(img, "Unknown", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

        cv2.imshow("Face Verification", img)

        if cv2.waitKey(1) == 27 or match_found:  # ESC or match found
            break

    cap.release()
    cv2.destroyAllWindows()

    if match_found:
        # Update exit time
        matched_rows = df[df["Name"].str.lower() == input_name_lower]
        for idx in matched_rows.index:
            if pd.isna(df.at[idx, "Exit Time"]):
                exit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                df.at[idx, "Exit Time"] = exit_time
                print(f"Exit time marked for {input_name} at {exit_time}.")
                
                # Record notification of exit time
                log_exit_notification(f"Exit time recorded for {input_name} at {exit_time}.")
                break
        else:
            print("⚠️ Exit already marked or entry not found.")

        # Save back to Excel
        df.to_excel(excel_file, index=False)
    else:
        print("❌ Face not recognized. Exit not recorded.")
else:
    print("No action taken.")
