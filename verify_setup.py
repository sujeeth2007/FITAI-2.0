try:
    print("Testing Imports...")
    import cv2
    import mediapipe
    import numpy
    import flask
    from gtts import gTTS
    from playsound import playsound
    
    print("Imports Successful.")
    
    print("Testing Class Instantiation...")
    from pose_detector import PoseDetector
    from exercise_logic import ExerciseCounter
    from voice_feedback import VoiceFeedback
    
    pd = PoseDetector()
    ec = ExerciseCounter()
    vf = VoiceFeedback()
    print("Classes Instantiated Successfully.")
    
except ImportError as e:
    print(f"Import Error: {e}")
except Exception as e:
    print(f"Runtime Error: {e}")
