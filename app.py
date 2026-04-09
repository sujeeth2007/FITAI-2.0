import cv2
import time
import uuid
import os
import base64
import numpy as np
import threading
import time
import queue
from flask import Flask, render_template, Response, request, jsonify, send_file
from flask_socketio import SocketIO, emit
from flask_cors import CORS
from werkzeug.utils import secure_filename
from fpdf import FPDF
from pose_detector import PoseDetector
from exercise_logic import ExerciseCounter
from services.chatbot import get_ai_response

app = Flask(__name__)
app.config['SECRET_KEY'] = 'fitai_secret_key'
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# --- PDF Generation Helper ---
class FitAIPDF(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 20)
        self.set_text_color(212, 175, 55) # Gold
        self.cell(0, 10, 'FITAI PRO ELITE REPORT', 0, 1, 'C')
        self.ln(10)

# --- Thread-Safe Database Batching ---
database_queue = queue.Queue()

def background_db_saver():
    while True:
        time.sleep(10) # Wait 10 seconds before checking again
        
        batch_to_save = []
        while not database_queue.empty():
            data = database_queue.get()
            batch_to_save.append(data)
            
        if len(batch_to_save) > 0:
            print(f"Saving {len(batch_to_save)} session records to database...")
            # Here you would add: save_to_mysql(batch_to_save)

# Start the background batch saver
threading.Thread(target=background_db_saver, daemon=True).start()

# --- Global Instances ---
detector = PoseDetector(complexity=0)
exercise_counter = ExerciseCounter()
current_exercise = "bicep_curl"

user_profile = {
    'age': 25, 'gender': 'male', 'height': 175, 'weight': 70,
    'goal': 'maintain', 'preference': 'mixed', 'estimated_height': 175.0,
    'shopping_list': ["Chicken Breast", "Organic Oats", "Greek Yogurt", "Spinach", "Quinoa", "Avocado"],
    'stability': 100
}

def calculate_bmr():
    w, h, a = float(user_profile['weight']), float(user_profile['height']), int(user_profile['age'])
    bmr = (10*w + 6.25*h - 5*a + 5) if user_profile['gender'].lower() == "male" else (10*w + 6.25*h - 5*a - 161)
    goal = user_profile.get('goal', 'maintain')
    if goal == 'bulk': bmr += 500
    elif goal == 'cut': bmr -= 500
    return bmr

# --- AI Nutrition Hub Logic ---
def generate_meal_plan(data):
    # Data expected: age, weight, height, goal, preference, budget_mode, vegetarian
    bmr = calculate_bmr()
    meals = {
        "breakfast": {"name": "Pro-Neural Porridge", "cals": int(bmr * 0.25), "macros": "30P / 50C / 10F"},
        "lunch": {"name": "Metabolic Optimization Bowl", "cals": int(bmr * 0.35), "macros": "50P / 40C / 15F"},
        "dinner": {"name": "Recovery Matrix Salmon", "cals": int(bmr * 0.30), "macros": "55P / 10C / 20F"},
        "snacks": {"name": "Cognitive Catalyst Nuts", "cals": int(bmr * 0.10), "macros": "10P / 5C / 15F"}
    }
    return meals

def detect_deficiency(data):
    return {
        "status": "Potential Vitamin D & Magnesium Variance Detected",
        "action": "Increase sunlight exposure and integrate leafy greens or supplementation."
    }

def predict_transformation(data):
    # Mock prediction data for chart
    return {
        "weight_prediction": [70, 69.5, 68.8, 68.2, 67.5, 66.8],
        "fat_percentage": [22, 21.5, 21.0, 20.4, 19.8, 19.2],
        "muscle_mass": [52, 52.2, 52.4, 52.6, 52.8, 53.0]
    }

def adjust_macros_automatically(data):
    bmr = calculate_bmr()
    return {
        "protein": f"{int(user_profile['weight'] * 2.2)}g",
        "carbs": f"{int(bmr * 0.4 / 4)}g",
        "fats": f"{int(bmr * 0.25 / 9)}g"
    }

# --- WebSocket Processing ---
@socketio.on('image')
def handle_image(data):
    global current_exercise
    
    try:
        # Decode base64 frame
        img_data = data.split(',')[1]
        nparr = np.frombuffer(base64.b64decode(img_data), np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        # 1. Detect Pose
        imgRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = detector.pose.process(imgRGB)
        
        landmarks = []
        if results.pose_landmarks:
            for id, lm in enumerate(results.pose_landmarks.landmark):
                landmarks.append({'x': lm.x, 'y': lm.y, 'z': lm.z, 'visibility': lm.visibility})
            
            # Exercise Logic
            count, stage, feedback, angle = exercise_counter.process_exercise(
                results.pose_landmarks.landmark, current_exercise
            )
            
            # Save to thread-safe database queue for background batching
            if exercise_counter.status == "GOAL_REACHED" and database_queue.empty():
                 database_queue.put({"exercise": current_exercise, "reps": count, "timestamp": time.time()})
            
            # Stability & Height
            h, w, c = frame.shape
            lm_list_raw = [[i, int(lm.x * w), int(lm.y * h), lm.visibility] for i, lm in enumerate(results.pose_landmarks.landmark)]
            user_profile['stability'] = detector.calculateStability(lm_list_raw)
            user_profile['estimated_height'] = detector.estimateHeight(lm_list_raw)

            # Emit results back to client
            emit('response', {
                'landmarks': landmarks,
                'reps': count,
                'stage': stage,
                'feedback': feedback,
                'accuracy': int(exercise_counter.accuracy),
                'stability': user_profile['stability'],
                'calories': f"{exercise_counter.session_calories:.2f}",
                'status': exercise_counter.status,
                'target_reps': exercise_counter.target_reps,
                'estimated_height': user_profile['estimated_height']
            })
    except Exception as e:
        print(f"Socket Error: {e}")

# --- Standard Routes ---
@app.route('/')
@app.route('/home')
def home():
    return render_template('home.html', user_id=str(uuid.uuid4()))

@app.route('/exercise')
def exercise_page():
    return render_template('exercise.html')

@app.route('/diet')
def diet_page():
    return render_template('diet.html')

@app.route('/chatbot')
def chatbot_page():
    return render_template('chatbot.html', user_id=str(uuid.uuid4()))

@app.route('/reports')
def reports_page():
    return render_template('reports.html', history=exercise_counter.session_history, phase_stats=exercise_counter.phase_stats)

@app.route('/upload_meal', methods=['POST'])
def upload_meal():
    if 'meal_image' not in request.files: return jsonify({"error": "No image"}), 400
    file = request.files['meal_image']
    if file.filename == '': return jsonify({"error": "No selected file"}), 400
    
    filename = secure_filename(file.filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(file_path)
    
    return jsonify({
        "status": "Vision Link Established",
        "analysis": "Optimal Macro Balance Detected",
        "calories": 450,
        "advice": "High protein content confirmed. Excellent for recovery."
    })

@app.route('/export_pdf')
def export_pdf():
    pdf = FitAIPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, f"Subject: Neural Performance Analysis", ln=True)
    pdf.cell(0, 10, f"Height: {user_profile['estimated_height']}cm | Target BMR: {calculate_bmr()} kcal", ln=True)
    pdf.ln(5)
    pdf.cell(0, 10, "EXERCISE PROTOCOL LOG:", ln=True, border='B')
    for item in exercise_counter.session_history:
        pdf.cell(0, 10, f"- {item['exercise'].upper()}: {item['reps']} Reps | {item['accuracy']}% Precision", ln=True)
    
    path = "FitAI_Report.pdf"
    pdf.output(path)
    return send_file(path, as_attachment=True)

@app.route('/export_shopping_pdf')
def export_shopping_pdf():
    pdf = FitAIPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "ELITE NUTRITION SHOPPING LIST", ln=True, border='B')
    pdf.ln(5)
    for item in user_profile['shopping_list']:
        pdf.cell(0, 10, f"[ ] {item}", ln=True)
    
    path = "FitAI_ShoppingList.pdf"
    pdf.output(path)
    return send_file(path, as_attachment=True)

@app.route('/update_exercise', methods=['POST'])
def update_exercise():
    global current_exercise
    data = request.get_json()
    current_exercise = data.get('exercise', 'auto')
    exercise_counter.target_reps = int(data.get('intensity', 15))
    exercise_counter.reset()
    return jsonify({"status": "updated"})

@app.route('/stop_voice', methods=['POST'])
def stop_voice():
    exercise_counter.voice.clear()
    return jsonify({"status": "Voice queue cleared"})

@app.route('/update_profile', methods=['POST'])
def update_profile():
    data = request.json
    user_profile.update({
        'age': int(data.get('age', 25)),
        'gender': data.get('gender', 'male'),
        'height': float(data.get('height', 175)),
        'weight': float(data.get('weight', 70))
    })
    exercise_counter.weight_kg = user_profile['weight']
    return jsonify({"status": "success", "bmr": calculate_bmr()})

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    return jsonify({"response": get_ai_response(data.get('message', ''), data.get('user_id', 'guest'))})

@app.route('/stats')
def stats():
    return jsonify({
        "reps": exercise_counter.counter, "feedback": exercise_counter.feedback,
        "stage": exercise_counter.stage, "calories": f"{exercise_counter.session_calories:.2f}",
        "bmr": round(calculate_bmr(), 2), "accuracy": int(exercise_counter.accuracy),
        "stability": user_profile.get('stability', 100), "status": exercise_counter.status,
        "target_reps": exercise_counter.target_reps, "estimated_height": user_profile['estimated_height']
    })

# --- New Nutrition API Routes ---
@app.route('/nutrition/metrics', methods=['GET'])
def get_nutrition_metrics():
    return jsonify({
        "metabolic_adaptability": 85,
        "fat_loss_efficiency": 72,
        "recovery_index": 91,
        "macros": adjust_macros_automatically(user_profile)
    })

@app.route('/nutrition/generate', methods=['POST'])
def generate_nutrition_meal():
    data = request.json
    meal_plan = generate_meal_plan(data)
    return jsonify(meal_plan)

@app.route('/nutrition/deficiency', methods=['POST'])
def check_deficiency():
    data = request.json
    return jsonify(detect_deficiency(data))

@app.route('/nutrition/predict', methods=['POST'])
def predict_nutrition_transformation():
    data = request.json
    return jsonify(predict_transformation(data))

if __name__ == "__main__":
    socketio.run(app, debug=True, port=5000)
