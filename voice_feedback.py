import os
import time
import threading
import queue
from gtts import gTTS
from playsound import playsound

class VoiceFeedback:
    def __init__(self):
        self.message_queue = queue.Queue()
        self.last_message = ""
        self.last_speak_time = 0
        self.cooldown = 3.0  # Seconds between same messages
        self.is_speaking = False
        
        # Start the worker thread
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()

    def clear(self):
        """Immediately clear all pending TTS speech from the queue"""
        with self.message_queue.mutex:
            self.message_queue.queue.clear()

    def speak(self, text, force=False, clear_queue=False):
        if clear_queue:
            self.clear()
            
        current_time = time.time()
        
        # Prevent spamming the same message
        if not force:
            if text == self.last_message and (current_time - self.last_speak_time) < self.cooldown:
                return
        
        self.last_message = text
        self.last_speak_time = current_time
        self.message_queue.put(text)

    def _worker(self):
        while True:
            text = self.message_queue.get()
            if text is None:
                break
            
            try:
                self.is_speaking = True
                # Generate audio
                tts = gTTS(text=text, lang='en')
                filename = "temp_voice.mp3"
                
                # Save to file (handling potential file lock issues by unique naming if needed, 
                # but simplistic overwrite for this project)
                # To avoid permission errors on Windows if file is busy, we use unique names
                unique_filename = f"voice_{int(time.time())}.mp3"
                tts.save(unique_filename)
                
                # Play audio
                playsound(unique_filename)
                
                # Cleanup
                if os.path.exists(unique_filename):
                    os.remove(unique_filename)
                    
            except Exception as e:
                print(f"Voice Error: {e}")
            finally:
                self.is_speaking = False
                self.message_queue.task_done()
