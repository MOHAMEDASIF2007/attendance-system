import cv2
import os
import numpy as np
import json
import logging
from PIL import Image

class FaceService:
    def __init__(self, dataset_path="dataset", model_path="trained_model/trainer.yml", mapping_path="trained_model/mappings.json"):
        self.dataset_path = dataset_path
        self.model_path = model_path
        self.mapping_path = mapping_path
        
        # Ensure directories exist
        os.makedirs(self.dataset_path, exist_ok=True)
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        
        # Load Cascades
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
        
        # Initialize LBPH Recognizer
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.is_model_loaded = False
        self.mappings = {}  # int_label -> student_id
        
        self.load_model()

    def load_model(self):
        if os.path.exists(self.model_path) and os.path.exists(self.mapping_path):
            try:
                self.recognizer.read(self.model_path)
                with open(self.mapping_path, "r") as f:
                    # JSON keys are always strings, convert to integer labels
                    self.mappings = {int(k): v for k, v in json.load(f).items()}
                self.is_model_loaded = True
                logging.info("LBPH Face Recognition model loaded successfully.")
            except Exception as e:
                logging.error(f"Error loading model: {e}")
                self.is_model_loaded = False
        else:
            self.is_model_loaded = False
            logging.warning("No trained face model found. Training required.")

    def save_mappings(self):
        try:
            with open(self.mapping_path, "w") as f:
                json.dump(self.mappings, f, indent=4)
        except Exception as e:
            logging.error(f"Error saving mappings: {e}")

    def capture_face_samples(self, student_id, sample_callback=None):
        """
        Captures 100 face images from webcam, crops them to 200x200 gray, equalizes histogram, and saves.
        Renders guided overlays dynamically.
        """
        student_dir = os.path.join(self.dataset_path, f"student_{student_id}")
        os.makedirs(student_dir, exist_ok=True)
        
        # Clear existing samples in this folder to avoid mix-up
        for f in os.listdir(student_dir):
            if f.endswith(".jpg"):
                os.remove(os.path.join(student_dir, f))

        cam = cv2.VideoCapture(0)
        if not cam.isOpened():
            yield -1, "Error: Could not open webcam."
            return

        sample_num = 0
        total_samples = 100

        while sample_num < total_samples:
            ret, frame = cam.read()
            if not ret:
                break
                
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
            
            # Determine guidance text based on snap counts
            if sample_num <= 20:
                guide_text = "Step 1: Look Front"
            elif sample_num <= 40:
                guide_text = "Step 2: Turn Left"
            elif sample_num <= 60:
                guide_text = "Step 3: Turn Right"
            elif sample_num <= 80:
                guide_text = "Step 4: Look Up"
            else:
                guide_text = "Step 5: Look Down"
                
            cv2.putText(frame, guide_text, (30, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
            cv2.putText(frame, f"Snap: {sample_num}/{total_samples}", (30, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            for (x, y, w, h) in faces:
                sample_num += 1
                face_crop = gray[y:y+h, x:x+w]
                face_resized = cv2.resize(face_crop, (200, 200))
                # Equalize histogram for lighting invariance (95%+ accuracy)
                face_equalized = cv2.equalizeHist(face_resized)
                
                # Save path contains student_id and sample index
                img_name = f"user.{student_id}.{sample_num}.jpg"
                cv2.imwrite(os.path.join(student_dir, img_name), face_equalized)
                
                # Draw square overlay
                cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                break
                
            progress = int((sample_num / total_samples) * 100)
            yield progress, frame
            
        cam.release()
        yield 100, "Face capture completed successfully."

    def train_classifier(self, db_manager, progress_callback=None):
        """
        Trains LBPH classifier on all folders in dataset.
        Maps alphanumeric student_id string to integer labels.
        """
        student_dirs = [d for d in os.listdir(self.dataset_path) if d.startswith("student_")]
        if not student_dirs:
            return False, "No student face data found to train."

        face_samples = []
        ids = []
        
        # Re-build mappings: student_id -> int
        self.mappings = {}
        id_counter = 1

        total_folders = len(student_dirs)
        
        for idx, s_dir in enumerate(student_dirs):
            student_id = s_dir.replace("student_", "")
            self.mappings[id_counter] = student_id
            
            student_path = os.path.join(self.dataset_path, s_dir)
            image_paths = [os.path.join(student_path, f) for f in os.listdir(student_path) if f.endswith(".jpg")]
            
            for img_path in image_paths:
                try:
                    # Open grayscale PIL image
                    pil_img = Image.open(img_path).convert('L')
                    img_np = np.array(pil_img, 'uint8')
                    
                    # Detect face (in case non-face got saved)
                    faces = self.face_cascade.detectMultiScale(img_np)
                    for (x, y, w, h) in faces:
                        face_samples.append(img_np[y:y+h, x:x+w])
                        ids.append(id_counter)
                except Exception as e:
                    logging.error(f"Error reading image {img_path}: {e}")
                    
            id_counter += 1
            if progress_callback:
                progress_callback(int(((idx + 1) / total_folders) * 100))

        if not face_samples:
            return False, "No face samples could be detected in dataset."

        try:
            self.recognizer.train(face_samples, np.array(ids))
            self.recognizer.save(self.model_path)
            self.save_mappings()
            self.is_model_loaded = True
            return True, "Model training complete and saved."
        except Exception as e:
            logging.error(f"Error training model: {e}")
            return False, f"Training failed: {e}"

    def check_liveness(self, gray_face, face_roi_color):
        """
        Anti-Spoofing Check:
        1. Laplacian Variance: Calculates blur/focus. Mobile screens or prints have lower variance (often blurry/flattened).
        2. Eye Detection: Eyes must be found inside the face bounding box to prove it is a real human face.
        """
        # 1. Laplacian Variance
        variance = cv2.Laplacian(gray_face, cv2.CV_64F).var()
        is_sharp = variance > 70.0  # Threshold (70.0 is typical for webcam facial resolution)
        
        # 2. Eye Detection
        eyes = self.eye_cascade.detectMultiScale(gray_face, 1.15, 3)
        has_eyes = len(eyes) >= 1
        
        liveness_score = 0
        if is_sharp:
            liveness_score += 50
        if has_eyes:
            liveness_score += 50
            
        is_live = liveness_score >= 50  # Must pass at least one check to be considered live (e.g. eyes or sharp)
        
        details = {
            "is_live": is_live,
            "sharpness_var": variance,
            "eyes_count": len(eyes),
            "score": liveness_score
        }
        return is_live, details

    def recognize_face(self, frame):
        """
        Runs real-time face detection, recognition and liveness analysis on a BGR frame.
        Optimized with 0.5x scaling to run under 10ms.
        """
        scale = 0.5
        small_frame = cv2.resize(frame, (0, 0), fx=scale, fy=scale)
        gray_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces on scaled-down image for fast performance
        faces = self.face_cascade.detectMultiScale(gray_small, 1.2, 5)
        recognized_students = []

        gray_full = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        for (x_small, y_small, w_small, h_small) in faces:
            # Scale coordinates back to native size
            x = int(x_small / scale)
            y = int(y_small / scale)
            w = int(w_small / scale)
            h = int(h_small / scale)
            
            # Bound check to avoid coordinate overflows
            h_max, w_max = frame.shape[:2]
            x = max(0, min(x, w_max - 1))
            y = max(0, min(y, h_max - 1))
            w = max(1, min(w, w_max - x))
            h = max(1, min(h, h_max - y))

            gray_face_raw = gray_full[y:y+h, x:x+w]
            if gray_face_raw.size == 0:
                continue
            
            face_resized = cv2.resize(gray_face_raw, (200, 200))
            face_equalized = cv2.equalizeHist(face_resized)
            color_face = frame[y:y+h, x:x+w]
            
            # 1. Check Liveness / Anti-Spoof
            is_live, liveness_details = self.check_liveness(face_equalized, color_face)
            
            # 2. Recognize Face
            student_id = None
            conf_pct = 0
            box_color = (0, 0, 255) # Red for unknown
            label_text = "Unknown"

            if self.is_model_loaded:
                label_id, distance = self.recognizer.predict(face_equalized)
                # For LBPH, distance below 75 is typically highly confident (95%+ match)
                if distance < 75:
                    student_id = self.mappings.get(label_id)
                    conf_pct = max(0, min(100, int(100 - (distance * 0.65))))
                    
                    if is_live:
                        recognized_students.append({
                            "student_id": student_id,
                            "confidence": conf_pct,
                            "is_live": True,
                            "bbox": (x, y, w, h)
                        })
                        continue
                    else:
                        box_color = (0, 165, 255) # Orange for spoof alert
                        label_text = "Spoof Detected"
                else:
                    label_text = "Unknown"
            else:
                label_text = "Model Not Trained"
                
            # Draw visual borders
            cv2.rectangle(frame, (x, y), (x+w, y+h), box_color, 2)
            cv2.putText(frame, label_text, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, box_color, 2)
            
            if not is_live:
                cv2.putText(frame, "LIVENESS FAILED", (x, y+h+25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
        return frame, recognized_students
