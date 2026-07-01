import cv2
import numpy as np
import face_recognition
import os
import subprocess
import pyttsx3
import tkinter as tk
from PIL import Image, ImageTk
import time

# Initialize text-to-speech engine
engine = pyttsx3.init()

def speak(text):
    engine.say(text)
    engine.runAndWait()

# Define the directory where registered faces are stored
FACE_DIR = "faces"

def load_known_faces():
    known_faces = []
    known_names = []
    
    if not os.path.exists(FACE_DIR):
        speak("Error. Face directory not found.")
        return known_faces, known_names

    # Supported image extensions
    valid_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    
    for file in os.listdir(FACE_DIR):
        # Skip hidden files like .DS_Store and check for valid image extensions
        if file.startswith('.') or os.path.splitext(file)[1].lower() not in valid_extensions:
            continue
            
        img_path = os.path.join(FACE_DIR, file)
        try:
            img = face_recognition.load_image_file(img_path)
            
            encodings = face_recognition.face_encodings(img)
            if encodings:  # Ensure an encoding exists
                known_faces.append(encodings[0])
                known_names.append(os.path.splitext(file)[0])  # Use filename as name
            else:
                print(f"No face found in {file}")
        except Exception as e:
            print(f"Error processing {file}: {e}")
    
    print(f"Loaded {len(known_faces)} known faces")
    return known_faces, known_names

class FaceRecognitionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Home Automation and Security System")
        self.root.geometry("1470x810")
        
        self.label = tk.Label(root, text="Face Authentication", font=("Arial", 20))
        self.label.pack()
        
        # Replace video feed with an attractive image or message
        try:
            self.attractive_image = Image.open("Homeauto.jpg")  # Replace with your image path
            self.attractive_image = self.attractive_image.resize((1200, 700), Image.Resampling.LANCZOS)
            self.attractive_image = ImageTk.PhotoImage(self.attractive_image)
            
            self.image_label = tk.Label(root, image=self.attractive_image)
            self.image_label.pack()
        except Exception as e:
            print(f"Error loading background image: {e}")
            # Fallback if image doesn't exist
            self.image_label = tk.Label(root, text="Smart Home Automation System", font=("Arial", 24))
            self.image_label.pack()
        
        self.status_label = tk.Label(root, text="Status: Initializing...", font=("Arial", 16), fg="blue")
        self.status_label.pack()
        
        self.known_faces, self.known_names = load_known_faces()
        
        self.cap = cv2.VideoCapture(0)
        
        # Show UI first and then delay face scanning
        speak("Welcome to the Smart Home Automation System.")
        time.sleep(2)
        speak("Please wait. Face scanning will start in a few seconds.")
        self.status_label.config(text="Waiting for face scan...", fg="orange")
        self.root.after(2000, self.start_face_recognition)  # Delay scanning by 2 seconds
    
    def start_face_recognition(self):
        speak("Scanning the face. Please look towards the camera.")
        self.status_label.config(text="Scanning...", fg="blue")
        self.update_video()
    
    def update_video(self):
        ret, frame = self.cap.read()
        if ret:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            if not face_locations:
                self.status_label.config(text="No face detected. Please look towards the camera.", fg="red")
                # Don't speak every time to avoid repetition
            else:
                for encoding, location in zip(face_encodings, face_locations):
                    matches = face_recognition.compare_faces(self.known_faces, encoding, tolerance=0.4)  
                    # Lower values (e.g., 0.4) make the matching stricter, reducing false positives.

                    name = "Unknown"
                    
                    if True in matches:
                        match_index = matches.index(True)
                        name = self.known_names[match_index]
                        self.status_label.config(text=f"Access Granted: {name}", fg="green")
                        speak(f"Face matches. Welcome {name}")
                        self.cap.release()
                        cv2.destroyAllWindows()
                        subprocess.run(["/usr/local/bin/python3", "home_UI.py"])  # Launch home UI
                        return
                    else:
                        self.status_label.config(text="Access Denied", fg="red")
                        speak("Face does not match. Access denied.")

        self.root.after(2000, self.update_video)  # Delay next scan to avoid repeated speech output

    def close_app(self):
        self.cap.release()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = FaceRecognitionApp(root)
    root.protocol("WM_DELETE_WINDOW", app.close_app)
    root.mainloop()