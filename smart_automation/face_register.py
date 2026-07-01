import tkinter as tk
from tkinter import messagebox
import cv2
import os
from PIL import Image, ImageTk
import pyttsx3

# Initialize text-to-speech engine
engine = pyttsx3.init()

def speak(text):
    engine.say(text)
    engine.runAndWait()

# Ensure that the "faces" directory exists
if not os.path.exists("faces"):
    os.makedirs("faces")

BG_COLOR = "#f0f8ff"  # Light blue background for a pleasant look

class RegistrationFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_COLOR)
        self.master = master
        self.cap = None
        self.user_name = ""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Title label
        self.title_label = tk.Label(
            self,
            text="Register Your Face",
            font=("Helvetica", 26, "bold"),
            bg=BG_COLOR
        )
        self.title_label.grid(row=0, column=0, pady=20, sticky="n")

        # Video display area
        self.video_label = tk.Label(self, bg="black")
        self.video_label.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")

        # Controls frame for user name entry and buttons
        controls_frame = tk.Frame(self, bg=BG_COLOR)
        controls_frame.grid(row=2, column=0, pady=10)

        self.prompt_label = tk.Label(
            controls_frame,
            text="Enter your name for registration:",
            font=("Helvetica", 18),
            bg=BG_COLOR
        )
        self.prompt_label.pack(pady=5)

        self.name_entry = tk.Entry(controls_frame, font=("Helvetica", 16))
        self.name_entry.pack(pady=5)

        self.register_button = tk.Button(
            controls_frame,
            text="Start Registration",
            font=("Helvetica", 16),
            command=self.start_registration
        )
        self.register_button.pack(pady=5)

        # Capture button (initially not packed)
        self.capture_button = tk.Button(
            controls_frame,
            text="Capture Face",
            font=("Helvetica", 16),
            command=self.capture_face
        )

    def start_registration(self):
        # Get the user name
        self.user_name = self.name_entry.get().strip()
        if not self.user_name:
            speak("Please enter a name.")
            messagebox.showerror("Error", "Please enter a name.")
            return

        speak(f"Hello {self.user_name}, please look into the camera.")
        # Update the UI instructions and disable further edits
        self.prompt_label.config(text=f"Hello {self.user_name}, please look into the camera")
        self.register_button.config(state="disabled")
        self.name_entry.config(state="disabled")

        # Start the webcam (set a higher resolution for a larger view)
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        # Show the capture button now that the video feed is running
        self.capture_button.pack(pady=10)
        self.update_video()

    def update_video(self):
        if self.cap:
            ret, frame = self.cap.read()
            if ret:
                # Apply mirror effect (horizontal flip)
                frame = cv2.flip(frame, 1)
                
                # Convert the frame from BGR (OpenCV) to RGB (PIL)
                cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                height, width, _ = cv2image.shape
                desired_width = 800  # Increase width to show more of the face
                scale = desired_width / width
                new_height = int(height * scale)
                cv2image = cv2.resize(cv2image, (desired_width, new_height))
                img = Image.fromarray(cv2image)
                imgtk = ImageTk.PhotoImage(image=img)
                self.video_label.imgtk = imgtk  # Keep a reference
                self.video_label.configure(image=imgtk)
        self.after(10, self.update_video)

    def capture_face(self):
        if self.cap:
            ret, frame = self.cap.read()
            if ret:
                # Apply mirror effect (horizontal flip) before saving
                frame = cv2.flip(frame, 1)
                
                # Save the image as faces/{name}.jpg
                filename = os.path.join("faces", f"{self.user_name}.jpg")
                cv2.imwrite(filename, frame)
                speak(f"Face registered for {self.user_name}.")
                messagebox.showinfo("Success", f"Face registered for {self.user_name}!")
                # Release the webcam and close the window
                self.cap.release()
                self.master.destroy()
            else:
                speak("Failed to capture face. Please try again.")
                messagebox.showerror("Error", "Failed to capture face. Please try again.")

class RegistrationApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Home Automation and Security System")
        self.geometry("1470x810")  # Set window size to 1200x800 pixels
        self.configure(bg=BG_COLOR)
        self.registration_frame = RegistrationFrame(self)
        self.registration_frame.pack(fill="both", expand=True)

if __name__ == "__main__":
    speak("Welcome to the Smart Home Automation face registration system for security. Please enter your name to begin.")
    app = RegistrationApp()
    app.mainloop()
