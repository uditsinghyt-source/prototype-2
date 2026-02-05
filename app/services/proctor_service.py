import cv2
import mediapipe as mp
import numpy as np
import base64

class ProctorService:
    def __init__(self):
        try:
            self.mp_face_detection = mp.solutions.face_detection
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_detection = self.mp_face_detection.FaceDetection(min_detection_confidence=0.5)
            self.face_mesh = self.mp_face_mesh.FaceMesh(min_detection_confidence=0.5, min_tracking_confidence=0.5)
            self.available = True
        except Exception as e:
            print(f"MediaPipe initialization failed: {e}")
            self.available = False

    def analyze_frame(self, image_data):
        if not self.available or not image_data:
            return []

        try:
            header, encoded = image_data.split(",", 1)
            nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        except Exception:
            return []

        flags = []
        try:
            # 1. Face Count
            results_detection = self.face_detection.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            if results_detection.detections:
                face_count = len(results_detection.detections)
                if face_count > 1:
                    flags.append("Multiple people detected")
            else:
                flags.append("No face detected")

            # 2. Gaze/Pose
            if results_detection.detections:
                results_mesh = self.face_mesh.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                if results_mesh.multi_face_landmarks:
                    for face_landmarks in results_mesh.multi_face_landmarks:
                        h, w, c = img.shape
                        nose_tip = face_landmarks.landmark[1]
                        nose_x = nose_tip.x * w
                        if nose_x < w * 0.2 or nose_x > w * 0.8:
                            flags.append("Looking away from screen")
        except Exception as e:
            print(f"Proctoring error: {e}")

        return flags
