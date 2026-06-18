# import cv2
# import os
# import json

# name = input("Enter student name: ")
# path = 'dataset'
# names_file = 'names.json'

# if not os.path.exists(path):
#     os.makedirs(path)

# # Load or create names.json
# if os.path.exists(names_file):
#     with open(names_file, 'r') as f:
#         names = json.load(f)
# else:
#     names = {}

# # Assign ID
# if name not in names:
#     new_id = max([int(i) for i in names.values()], default=0) + 1
#     names[name] = str(new_id)

#     with open(names_file, 'w') as f:
#         json.dump(names, f)

# cam = cv2.VideoCapture(0)
# detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# sampleNum = 0
# while True:
#     ret, img = cam.read()
#     if not ret:
#         break
#     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#     faces = detector.detectMultiScale(gray, 1.3, 5)

#     for (x, y, w, h) in faces:
#         sampleNum += 1
#         id_ = names[name]
#         cv2.imwrite(f"{path}/User.{id_}.{sampleNum}.jpg", gray[y:y+h, x:x+w])
#         cv2.rectangle(img, (x, y), (x+w, y+h), (255, 0, 0), 2)
#         cv2.imshow('Face', img)

#     if cv2.waitKey(1) == 27 or sampleNum >= 50:
#         break

# cam.release()
# cv2.destroyAllWindows()
import cv2
import os
import json

name = input("Enter student name: ")
path = 'dataset'
names_file = 'names.json'

if not os.path.exists(path):
    os.makedirs(path)

# Load or create names.json
if os.path.exists(names_file):
    with open(names_file, 'r') as f:
        names = json.load(f)
else:
    names = {}

# Assign ID
if name not in names:
    new_id = max([int(i) for i in names.values()], default=0) + 1
    names[name] = str(new_id)

    with open(names_file, 'w') as f:
        json.dump(names, f)

cam = cv2.VideoCapture(0)

if not cam.isOpened():
    print("❌ Error: Could not open camera.")
    exit()

print("✅ Camera opened successfully. Starting face capture...")

detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
sampleNum = 0

while True:
    ret, img = cam.read()
    if not ret:
        print("⚠️ Failed to capture frame.")
        break

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = detector.detectMultiScale(gray, 1.3, 5)

    if len(faces) == 0:
        print("🔍 No faces detected in this frame.")
    else:
        for (x, y, w, h) in faces:
            sampleNum += 1
            id_ = names[name]
            face_img = gray[y:y+h, x:x+w]
            cv2.imwrite(f"{path}/User.{id_}.{sampleNum}.jpg", face_img)
            cv2.rectangle(img, (x, y), (x+w, y+h), (255, 0, 0), 2)
            print(f"📸 Captured image {sampleNum}/50")

    cv2.imshow('Face Capture - Press ESC to exit', img)

    if cv2.waitKey(1) == 27 or sampleNum >= 50:
        print("✅ Face capture complete or ESC pressed. Exiting.")
        break

cam.release()
cv2.destroyAllWindows()
