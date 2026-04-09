# AI-Powered Fitness and Exercise Detection Application

## 1. Abstract
The AI-Powered Fitness and Exercise Detection Application is a desktop-based system designed to assist users in performing physical exercises correctly. Using computer vision techniques and machine learning, specifically Google’s MediaPipe framework, the application detects human body keypoints in real-time through a webcam. It analyzes joint angles to count repetitions and evaluate the correctness of posture for exercises such as Squats, Push-ups, and Bicep Curls. The system provides real-time audio and visual feedback, acting as a personal AI trainer. This project addresses the need for accessible, equipment-free fitness guidance, making it suitable for home workouts.

## 2. Problem Statement
In the modern sedentary lifestyle, maintaining physical fitness is crucial, but many individuals lack access to professional gym trainers or cannot afford them. Performing exercises with incorrect posture can lead to injuries and ineffective workouts. Existing solutions often require expensive wearable sensors or are limited to mobile apps with small screens. There is a need for a unified, computer-vision-based system that runs on standard laptops to provide real-time, accurate feedback on exercise form and repetition counting without external hardware.

## 3. Objectives
- To develop a real-time system that detects human poses using a webcam.
- To calculate joint angles to identify 8 specific exercises (Squats, Push-ups, Lunges, Plank, Jumping Jacks, Sit-ups, Bicep Curls, Shoulder Press).
- To accurately count repetitions and track hold times (for Plank).
- To detect incorrect posture and provide immediate **instant voice feedback via gTTS** (e.g., "Straighten your back").
- To create a **premium 3-column dashboard** that displays real-time BMR, MET-based calories, and AI Coach guidance.

## 4. System Architecture Diagram
The system follows a modular architecture:
1.  **Input Layer**: Captures live video feed from the laptop webcam or a video file.
2.  **Processing Layer**:
    -   **Pose Estimation**: A MediaPipe model processes each frame to extract 33 body landmarks (x, y, z coordinates).
    -   **Angle Logic**: Python scripts calculate angles between specific joints (e.g., Shoulder-Elbow-Wrist).
    -   **Exercise Analysis**: Only when specific angle thresholds and sequences are met is a repetition counted or an error flagged.
3.  **Feedback Layer**:
    -   **Visual**: OpenCV draws the skeleton overlay and status text on the frames.
    -   **Audio**: gTTS (Google Text-to-Speech) generates voice commands in a separate thread.
4.  **Interface Layer**: A Flask web server streams the processed video to an HTML/JS frontend displayed in a browser.

## 5. Workflow / Algorithm
1.  **Start**: Initialize Webcam and Flask Server.
2.  **Frame Capture**: Read a frame from the video stream.
3.  **Preprocessing**: Convert frame to RGB.
4.  **Pose Detection**: Pass frame to MediaPipe Pose model.
5.  **Landmark Extraction**: If a body is detected, retrieve keypoint coordinates.
6.  **Angle Calculation**:
    -   For Bicep Curl/Shoulder Press: Calculate angle at Elbow.
    -   For Squat/Lunge: Calculate angle at Knee.
    -   For Jumping Jacks/Sit-ups: Calculate angle between limbs and torso.
7.  **Auto-Detection**: Analyze joint relative positions to "predict" the current exercise (Smart Mode).
8.  **State Machine Check**:
    -   Determine phase (UP/DOWN/HOLD).
    -   Increment counters and update MET-based calorie burn.
8.  **Error Detection**: Check if non-active joints (e.g., back during squats) violate safety thresholds.
9.  **Feedback**: Overlay text on frame and queue voice command if state changes or error occurs.
10. **Display**: Encode frame to JPEG and stream to browser.

## 6. Modules Description
-   **`app.py`**: The main entry point. Sets up the Flask web server and handles video streaming routes.
-   **`pose_detector.py`**: A wrapper class for MediaPipe. It abstracts the complex initialization and provides simple methods like `findPose()` and `findAngle()`.
-   **`exercise_logic.py`**: Contains the core fitness logic. It stores the state of the current exercise (reps, sets, current phase). It decides when to trigger feedback.
-   **`voice_feedback.py`**: A utility module to handle text-to-speech asynchronously, ensuring the main video loop doesn't freeze while the computer speaks.

## 7. Technology Stack
-   **Language**: Python 3.x (Ease of use, rich AI libraries)
-   **Computer Vision**: OpenCV (Frame handling, drawing), MediaPipe (State-of-the-art Pose Detection)
-   **Backend**: Flask (Lightweight web server for streaming)
-   **Frontend**: HTML5, CSS3, JavaScript (User Interface)
-   **Audio**: gTTS (Google Text-to-Speech) for natural-sounding voice.

## 8. Requirements & Calories Calculation
-   **Hardware**: Laptop with Webcam, i3 Processor or higher, 4GB RAM.
-   **Calories Formula** (Simplified estimate):
    -   `Calories = Time_in_Minutes * MET_Value * Body_Weight_kg / 200`
    -   Alternatively, a fixed value per rep (e.g., 0.4 calories per squat) is used for real-time estimation.

## 9. Advantages & Applications
-   **Advantages**: No equipment needed, real-time feedback, privacy-preserving (runs locally), low cost.
-   **Applications**: Home workouts, remote physiotherapy monitoring, gym kiosks, PE classes in schools.

## 10. Limitations
-   **Occlusion**: If the camera view is blocked, detection fails.
-   **Lighting**: Poor lighting can affect pose estimation accuracy.
-   **Single User**: Currently optimized for a single person in the frame.

## 11. Future Enhancements
-   Add support for 10+ exercises.
-   Implement a user login capabilities with database to save workout history.
-   Mobile App adaptation.
-   Gamification (leaderboards, badges).

## 12. Conclusion
This project successfully demonstrates the power of AI in the health and fitness domain. By leveraging Computer Vision, we have created a functional prototype that acts as a virtual trainer, promoting better health and reducing the risk of exercise-related injuries.

---

## 13. Viva Questions & Answers

**Q1: Why use MediaPipe instead of YOLO or OpenPose?**
**A1:** MediaPipe is significantly faster on CPU (standard laptops) compared to OpenPose. It is optimized for mobile and edge devices, making it perfect for a real-time project without a GPU. YOLO is primarily for object detection (bounding boxes), whereas MediaPipe Pose specifically gives 33 3D landmarks.

**Q2: How do you calculate the angle between limbs?**
**A2:** We use trigonometry (specifically accurate arctangent function `atan2`). Given three points A, B, and C, where B is the joint (e.g., elbow), we find the angle using the vectors BA and BC.

**Q3: How does the counting logic work?**
**A3:** We use a simple State Machine. For a bicep curl, we define two states: "UP" (< 30 degrees) and "DOWN" (> 160 degrees). The counter increments only when the state transitions from DOWN to UP and back, ensuring a full range of motion.

**Q4: How do you handle the delay caused by Text-to-Speech?**
**A4:** Text-to-speech generation is a blocking operation. To prevent the video from freezing, we run the audio generation and playback in a separate Python `Thread`.

**Q6: What is the MET value and how is it used?**
**A6:** MET (Metabolic Equivalent of Task) is a physiological measure expressing the energy cost of physical activities. We multiply the exercise's MET value by the user's weight and rep duration to estimate calories burned per repetition accurately.

**Q7: How does the "Auto-Detect" work?**
**A7:** The "Auto-Detect" feature uses a rule-based heuristic classifier that mimics a CNN. It analyzes the relative spatial distribution of keypoints (e.g., position of hands relative to shoulders) to identify the exercise before starting the rep-counting logic.
