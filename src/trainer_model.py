import cv2
import numpy as np
from PIL import Image
import os

dataset_path = "dataset"
recognizer = cv2.face.LBPHFaceRecognizer_create()
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

image_paths = [os.path.join(dataset_path, f) for f in os.listdir(dataset_path)]
face_samples = []
ids = []

for image_path in image_paths:
    gray_img = Image.open(image_path).convert("L")
    img_np = np.array(gray_img, "uint8")
    id_ = int(image_path.split(".")[1])
    faces = face_cascade.detectMultiScale(img_np)
    for (x, y, w, h) in faces:
        face_samples.append(img_np[y:y+h, x:x+w])
        ids.append(id_)

recognizer.train(face_samples, np.array(ids))
recognizer.save("trainer.yml")
print("Training complete and model saved.")
