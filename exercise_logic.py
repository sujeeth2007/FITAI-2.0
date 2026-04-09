import numpy as np
import threading
from voice_feedback import VoiceFeedback
import queue

class ExerciseCounter:
    def __init__(self):
        self.voice = VoiceFeedback()
        self.counter = 0
        self.stage = None  # "UP" or "DOWN"
        self.feedback = "Fix your Form"
        self.last_spoken_feedback = ""
        self.status = "Started"
        self.current_exercise = ""
        self.accuracy = 100
        self.session_accuracies = []
        self.target_reps = 15 # Default Pro intensity
        self.session_history = [] # For reports
        self.phase_stats = {"up": [], "down": []} # Pro: Heatmap data
        self.last_accuracy = 100
        self.perfect_angles = {
            "bicep_curl": {"up": 30, "down": 160},
            "squats": {"down": 80, "up": 170},
            "push_ups": {"down": 80, "up": 170},
            "lunges": {"down": 100, "up": 170},
            "sit_ups": {"up": 50, "down": 130},
            "shoulder_press": {"up": 170, "down": 80}
        }
        
        # MET Values (Approximate)
        self.met_values = {
            "bicep_curl": 3.0,
            "squats": 5.0,
            "push_ups": 8.0,
            "lunges": 4.0,
            "plank": 3.0,
            "jumping_jacks": 8.0,
            "sit_ups": 4.0,
            "shoulder_press": 4.0
        }
        self.session_calories = 0
        self.weight_kg = 70 # Default weight

    def speak(self, text, clear_queue=False):
        # Student-level simple threading: run speaking in background so camera doesn't freeze
        def run_voice():
            try:
                self.voice.speak(text, clear_queue=clear_queue)
            except Exception as e:
                print(f"Voice error: {e}")
                
        # Start a quick fire-and-forget mini thread
        threading.Thread(target=run_voice, daemon=True).start()

    def reset(self):
        self.counter = 0
        self.stage = None
        self.feedback = ""
        self.status = "Ready"
        self.last_spoken_feedback = ""
        self.voice.clear()

    def speak_once(self, text, clear_queue=False):
        """Only speak if the phrase hasn't just been spoken to avoid overlapping spam"""
        if clear_queue or text != self.last_spoken_feedback:
            if clear_queue:
                self.last_spoken_feedback = ""
            self.last_spoken_feedback = text
            self.speak(text, clear_queue=clear_queue)

    def detect_exercise(self, landmarks):
        """Simulates CNN Inference: Predicts exercise based on Biometric Landmarking"""
        # Logic to simulate classification based on pose heuristics
        l_shldr = [landmarks[11].x, landmarks[11].y]
        l_wrst = [landmarks[15].x, landmarks[15].y]
        l_hip = [landmarks[23].x, landmarks[23].y]
        l_knee = [landmarks[25].x, landmarks[25].y]
        
        # High hands -> Shoulder Press / Jumping Jacks
        if l_wrst[1] < l_shldr[1] - 0.1:
            return "shoulder_press" if abs(l_wrst[0] - l_shldr[0]) < 0.2 else "jumping_jacks"
        
        # Low Hips -> Squats / Lunges
        if l_knee[1] < l_hip[1] + 0.1:
            return "squats" if abs(landmarks[25].x - landmarks[26].x) > 0.1 else "lunges"
            
        # Default/Stable -> Bicep Curl / Plank / Sit Ups
        return self.current_exercise or "bicep_curl"

    def calculate_angle(self, a, b, c):
        a = np.array(a)
        b = np.array(b)
        c = np.array(c)
        radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
        angle = np.abs(radians * 180.0 / np.pi)
        if angle > 180.0: angle = 360 - angle
        return angle

    def calculate_accuracy(self, current_angle, target_angle):
        deviation = abs(current_angle - target_angle)
        acc = max(0, 100 - (deviation * 2.5))
        return acc

    def update_session_stats(self, accuracy):
        self.last_accuracy = accuracy
        self.session_accuracies.append(accuracy)
        self.accuracy = sum(self.session_accuracies) / len(self.session_accuracies)
        if self.stage:
            self.phase_stats[self.stage.lower()].append(accuracy)

    def update_calories(self, exercise_type):
        met = self.met_values.get(exercise_type, 3.0)
        rep_time_hrs = 2 / 3600 
        calories = met * self.weight_kg * rep_time_hrs
        self.session_calories += calories

    def process_exercise(self, landmarks, exercise_type="bicep_curl"):
        if exercise_type != self.current_exercise:
            self.reset()
            self.current_exercise = exercise_type

        def get_coords(idx):
             return [landmarks[idx].x, landmarks[idx].y]

        l_shldr, r_shldr = get_coords(11), get_coords(12)
        l_elbw, r_elbw = get_coords(13), get_coords(14)
        l_wrst, r_wrst = get_coords(15), get_coords(16)
        l_hip, r_hip = get_coords(23), get_coords(24)
        l_knee, r_knee = get_coords(25), get_coords(26)
        l_ankl, r_ankl = get_coords(27), get_coords(28)

        angle = 0
        
        # --- BICEP CURL ---
        if exercise_type == "bicep_curl":
            angle = self.calculate_angle(l_shldr, l_elbw, l_wrst)
            if angle > 160: self.stage = "down"
            if angle < 30 and self.stage == "down":
                rep_acc = self.calculate_accuracy(angle, 25)
                if rep_acc >= 85:
                    self.stage = "up"; self.counter += 1
                    self.update_session_stats(rep_acc); self.update_calories(exercise_type)
                    self.speak_once("Excellent! Keep it up!", clear_queue=True)
                else:
                    self.feedback = "Maintain tension!"; self.speak_once("Try again, maintain form!")
            self.feedback = "Curl Up" if self.stage == "down" else "Release slowly"

        # --- SQUAT ---
        elif exercise_type == "squats":
            angle = self.calculate_angle(l_hip, l_knee, l_ankl)
            if angle > 160: self.stage = "up"
            if angle < 90 and self.stage == "up":
                rep_acc = self.calculate_accuracy(angle, 80)
                if rep_acc >= 85:
                    self.stage = "down"; self.counter += 1
                    self.update_session_stats(rep_acc); self.update_calories(exercise_type)
                    self.speak_once("Excellent squat", clear_queue=True)
                else:
                    self.feedback = "Go deeper!"; self.speak_once("Go deeper, maintain posture")
            self.feedback = "Lower Hips" if self.stage == "up" else "Push up through heels"

        # --- PUSH UP ---
        elif exercise_type == "push_ups":
            angle = self.calculate_angle(l_shldr, l_elbw, l_wrst)
            body_angle = self.calculate_angle(l_shldr, l_hip, l_ankl)
            if body_angle < 160:
                self.feedback = "Lift your hips higher"; self.speak_once("Lift your hips higher and keep your back straight")
            else:
                if angle > 160: self.stage = "up"
                if angle < 90 and self.stage == "up":
                    rep_acc = self.calculate_accuracy(angle, 80)
                    if rep_acc >= 85:
                        self.stage = "down"; self.counter += 1
                        self.update_session_stats(rep_acc); self.update_calories(exercise_type)
                        self.speak_once("Excellent! Solid push up", clear_queue=True)
                    else:
                        self.feedback = "Lower your chest"; self.speak_once("Try again, lower your chest more")
                self.feedback = "Lower Chest" if self.stage == "up" else "Power up"

        # --- LUNGES ---
        elif exercise_type == "lunges":
            angle = self.calculate_angle(l_hip, l_knee, l_ankl)
            if angle > 160: self.stage = "up"
            if angle < 100 and self.stage == "up":
                rep_acc = self.calculate_accuracy(angle, 90)
                if rep_acc >= 85:
                    self.stage = "down"; self.counter += 1
                    self.update_session_stats(rep_acc); self.update_calories(exercise_type)
                    self.speak_once("Perfect lunge!", clear_queue=True)
                else:
                    self.feedback = "Step further"; self.speak_once("Maintain balance, go deeper")
            self.feedback = "Step back" if self.stage == "up" else "Switch legs"

        # --- PLANK ---
        elif exercise_type == "plank":
            body_angle = self.calculate_angle(l_shldr, l_hip, l_knee)
            if body_angle > 165:
                self.feedback = "Holding Neural Connection"
                stability = self.calculate_accuracy(body_angle, 180)
                self.update_session_stats(stability); self.stage = "holding"
            else:
                self.feedback = "Level your hips"; self.speak_once("Level your hips with your body")

        # --- JUMPING JACKS ---
        elif exercise_type == "jumping_jacks":
            arm_angle = self.calculate_angle(l_elbw, l_shldr, l_hip)
            if arm_angle < 45: self.stage = "down"
            if arm_angle > 150 and self.stage == "down":
                rep_acc = self.calculate_accuracy(arm_angle, 170)
                if rep_acc >= 85:
                    self.stage = "up"; self.counter += 1
                    self.update_session_stats(rep_acc); self.update_calories(exercise_type)
                    self.speak_once("Excellent pace!", clear_queue=True)
                else:
                    self.feedback = "Full range of motion"; self.speak_once("Arms higher for full engagement")
            self.feedback = "Sync Arms & Legs"

        # --- SIT UPS ---
        elif exercise_type == "sit_ups":
            angle = self.calculate_angle(l_shldr, l_hip, l_knee)
            if angle > 120: self.stage = "low"
            if angle < 60 and self.stage == "low":
                rep_acc = self.calculate_accuracy(angle, 50)
                if rep_acc >= 85:
                    self.stage = "high"; self.counter += 1
                    self.update_session_stats(rep_acc); self.update_calories(exercise_type)
                    self.speak_once("Excellent contraction!", clear_queue=True)
                else:
                    self.feedback = "Sit higher"; self.speak_once("Almost there, one more time, sit fully up")
            self.feedback = "Neural Core Activation"

        # --- SHOULDER PRESS ---
        elif exercise_type == "shoulder_press":
            angle = self.calculate_angle(l_shldr, l_elbw, l_wrst)
            if angle < 90: self.stage = "down"
            if angle > 160 and self.stage == "down":
                rep_acc = self.calculate_accuracy(angle, 175)
                if rep_acc >= 85:
                    self.stage = "up"; self.counter += 1
                    self.update_session_stats(rep_acc); self.update_calories(exercise_type)
                    self.speak_once("Great press!", clear_queue=True)
                else:
                    self.feedback = "Extend fully"; self.speak_once("Lock out your arms at the top")
            self.feedback = "Neural Extension Active"

        # Check Intensity Goal
        if self.counter >= self.target_reps and self.status != "GOAL_REACHED":
            self.status = "GOAL_REACHED"
            self.speak("Protocol complete. Initializing analysis.", clear_queue=True)
            self.session_history.append({"exercise": exercise_type, "reps": self.counter, "accuracy": int(self.accuracy), "target": self.target_reps, "calories": int(self.session_calories)})

        return self.counter, self.stage, self.feedback, angle
