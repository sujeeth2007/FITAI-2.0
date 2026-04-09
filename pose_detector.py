import cv2
import sys
sys.modules['tensorflow'] = None
import mediapipe as mp
import math

class PoseDetector:
    def __init__(self, mode=False, complexity=1, smooth=True, segmentation=False, smooth_segmentation=True,
                 detectionCon=0.5, trackCon=0.5):
        self.mode = mode
        self.complexity = complexity
        self.smooth = smooth
        self.segmentation = segmentation
        self.smooth_segmentation = smooth_segmentation
        self.detectionCon = detectionCon
        self.trackCon = trackCon

        self.mpDraw = mp.solutions.drawing_utils
        self.lmList = []
        self.prev_lmList = []
        self.stability_score = 100
        self.mpPose = mp.solutions.pose
        
        # Initialize MediaPipe Pose
        self.pose = self.mpPose.Pose(
            static_image_mode=self.mode,
            model_complexity=self.complexity,
            smooth_landmarks=self.smooth,
            enable_segmentation=self.segmentation,
            smooth_segmentation=self.smooth_segmentation,
            min_detection_confidence=self.detectionCon,
            min_tracking_confidence=self.trackCon
        )

    def findPose(self, img, draw=True):
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.pose.process(imgRGB)

        if self.results.pose_landmarks:
            if draw:
                # Custom Drawing (Cyberpunk Gold)
                h, w, c = img.shape
                # Define connection pairs for skeletal lines
                connections = [
                    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16), # Upper
                    (11, 23), (12, 24), (23, 24), # Torso
                    (23, 25), (24, 26), (25, 27), (26, 28) # Lower
                ]
                
                # Draw lines
                for p1_idx, p2_idx in connections:
                    lm1 = self.results.pose_landmarks.landmark[p1_idx]
                    lm2 = self.results.pose_landmarks.landmark[p2_idx]
                    x1, y1 = int(lm1.x * w), int(lm1.y * h)
                    x2, y2 = int(lm2.x * w), int(lm2.y * h)
                    # Metallic Gold color (B=55, G=175, R=212)
                    cv2.line(img, (x1, y1), (x2, y2), (55, 175, 212), 2)
                    cv2.circle(img, (x1, y1), 4, (0, 215, 255), cv2.FILLED) # Glowing joints
                
                # We still draw default landmarks optionally or just use custom
                # self.mpDraw.draw_landmarks(img, self.results.pose_landmarks, self.mpPose.POSE_CONNECTIONS)
        return img

    def findPosition(self, img, draw=True):
        self.lmList = []
        if self.results.pose_landmarks:
            for id, lm in enumerate(self.results.pose_landmarks.landmark):
                h, w, c = img.shape
                # cx, cy = int(lm.x * w), int(lm.y * h)
                # Keep float for precision if needed, but pixel int is standard for drawing
                cx, cy = int(lm.x * w), int(lm.y * h)
                self.lmList.append([id, cx, cy, lm.visibility])
                if draw:
                    cv2.circle(img, (cx, cy), 5, (255, 0, 0), cv2.FILLED)
        return self.lmList

    def estimateHeight(self, lmList):
        """Estimate height based on landmark distances (Shoulder to Ankle)"""
        # We calculate the pixel distance from Shoulder(11/12) to Ankle(27/28)
        # and use a multiplier (approx conversion based on standard body ratios)
        if len(lmList) > 28:
            l_shoulder = lmList[11][2]
            l_ankle = lmList[27][2]
            pixel_height = abs(l_ankle - l_shoulder)
            
            # Heuristic: Shoulder-to-Ankle is ~70-75% of total height
            # We assume a standard distance-to-pixel ratio or just provide a relative 'Pro Scale'
            # For demonstration, we'll use a dynamic scaling factor
            est_height = (pixel_height / 400) * 160 + 20 # Mock calibration
            return round(est_height, 1)
        return 0

    def calculateStability(self, lmList):
        """Calculate stability based on landmark jitter between frames"""
        if not self.prev_lmList or not lmList:
            self.prev_lmList = lmList
            return 100
        
        jitter = 0
        # Check core tracking points (Shoulders, Hips, Knees)
        core_pts = [11, 12, 23, 24, 25, 26]
        for idx in core_pts:
            if idx < len(lmList) and idx < len(self.prev_lmList):
                d = ((lmList[idx][1] - self.prev_lmList[idx][1])**2 + 
                     (lmList[idx][2] - self.prev_lmList[idx][2])**2)**0.5
                jitter += d
        
        self.prev_lmList = lmList
        # Normalize jitter to a 0-100 score (lower jitter = higher stability)
        self.stability_score = max(0, 100 - (jitter * 2))
        return round(self.stability_score, 1)

    def findAngle(self, img, p1, p2, p3, draw=True):
        # Retrieve landmarks based on ID
        # p1, p2, p3 are indices of landmarks
        if len(self.lmList) < max(p1, p2, p3):
            return 0
            
        x1, y1 = self.lmList[p1][1], self.lmList[p1][2]
        x2, y2 = self.lmList[p2][1], self.lmList[p2][2]
        x3, y3 = self.lmList[p3][1], self.lmList[p3][2]

        # Calculate Angle
        angle = math.degrees(math.atan2(y3 - y2, x3 - x2) -
                             math.atan2(y1 - y2, x1 - x2))
        
        if angle < 0:
            angle += 360

        # Optional: Standardize angle to be within specific output logic usually 0-180
        # depending on exercise, but 0-360 is also fine. 
        # For simplicity in exercises like curl, we often want the inner angle.
        if angle > 180:
             angle = 360 - angle

        # Draw
        if draw:
            cv2.line(img, (x1, y1), (x2, y2), (255, 255, 255), 3)
            cv2.line(img, (x3, y3), (x2, y2), (255, 255, 255), 3)
            cv2.circle(img, (x1, y1), 10, (0, 0, 255), cv2.FILLED)
            cv2.circle(img, (x1, y1), 15, (0, 0, 255), 2)
            cv2.circle(img, (x2, y2), 10, (0, 0, 255), cv2.FILLED)
            cv2.circle(img, (x2, y2), 15, (0, 0, 255), 2)
            cv2.circle(img, (x3, y3), 10, (0, 0, 255), cv2.FILLED)
            cv2.circle(img, (x3, y3), 15, (0, 0, 255), 2)
            
            # Put text
            cv2.putText(img, str(int(angle)), (x2 - 50, y2 + 50),
                        cv2.FONT_HERSHEY_PLAIN, 2, (0, 0, 255), 2)
        
        return angle
