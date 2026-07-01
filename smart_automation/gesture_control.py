import cv2
import mediapipe as mp
import serial
import time
import pyttsx3
import numpy as np
import csv
from datetime import datetime

# Initialize serial communication
arduino = serial.Serial('/dev/cu.usbserial-10', 9600, timeout=1)
time.sleep(2)

# Initialize MediaPipe Hands
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7, min_tracking_confidence=0.7)

# Initialize text-to-speech engine
engine = pyttsx3.init()

# Welcome message
welcome_message = "Welcome to Smart Gesture Control! Control your appliances with simple hand gestures."
print(welcome_message)
engine.say(welcome_message)
engine.runAndWait()

# Track appliance states
appliance_status = {
    "LIGHT": False,
    "FAN": False,
    "FRIDGE": False,
    "TV": False
}

# Define power consumption for each appliance (in watts)
appliance_power = {
    "LIGHT": 10,    # Example: 10 watts
    "FAN": 50,      # Example: 50 watts
    "FRIDGE": 200,  # Example: 200 watts
    "TV": 100       # Example: 100 watts
}

# CSV file setup
csv_file = "copy_of.csv"
csv_headers = ["timestamp", "appliance", "state", "power_consumption"]

# Create CSV file and write headers if it doesn't exist
try:
    with open(csv_file, mode='x', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(csv_headers)
except FileExistsError:
    pass  # File already exists, no need to write headers again

# Function to log appliance state changes to CSV
def log_to_csv(appliance, state):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    power_consumption = appliance_power[appliance] if state == "on" else 0
    with open(csv_file, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([timestamp, appliance, state, power_consumption])
    print(f"Logged to CSV: {appliance} turned {state}")  # Debugging statement

# Function to provide voice feedback
def speak(text):
    engine.say(text)
    engine.runAndWait()

# Gesture detection logic
last_gesture = None
gesture_start_time = None
GESTURE_HOLD_TIME = 1.5  # seconds

def detect_gesture(hand_landmarks, hand_label):
    global last_gesture, gesture_start_time, appliance_status

    fingers = []
    finger_tips = [8, 12, 16, 20]  # Index, Middle, Ring, Pinky
    finger_pip = [6, 10, 14, 18]  # PIP joint below tip

    for i in range(4):
        if hand_landmarks.landmark[finger_tips[i]].y < hand_landmarks.landmark[finger_pip[i]].y:
            fingers.append(1)  # Finger is UP
        else:
            fingers.append(0)  # Finger is DOWN

    command = None

    if hand_label == "Right":
        if fingers == [1, 0, 0, 0]:  # Index finger up
            command = "LIGHT_ON"
        elif fingers == [1, 1, 0, 0]:  # Index + Middle up
            command = "FAN_ON"
        elif fingers == [1, 1, 1, 0]:  # Index + Middle + Ring up
            command = "FRIDGE_ON"
        elif fingers == [1, 1, 1, 1]:  # All fingers up
            command = "TV_ON"
    
    elif hand_label == "Left":
        if fingers == [0, 0, 0, 0]:  # All fingers down
            command = "LIGHT_OFF"
        elif fingers == [0, 0, 0, 1]:  # Only pinky up
            command = "FAN_OFF"
        elif fingers == [0, 0, 1, 1]:  # Ring + Pinky up
            command = "FRIDGE_OFF"
        elif fingers == [0, 1, 1, 1]:  # Middle + Ring + Pinky up
            command = "TV_OFF"

    # New Exit Gesture: Only Index and Pinky fingers up
    if fingers == [1, 0, 0, 1]:  
        speak("Exiting the system")
        print("Exiting the system")
        cap.release()
        cv2.destroyAllWindows()
        arduino.close()
        exit()

    # Check if gesture remains stable for GESTURE_HOLD_TIME
    current_time = time.time()
    if command:
        if last_gesture == command:
            if current_time - gesture_start_time >= GESTURE_HOLD_TIME:
                appliance_name = command.replace("_ON", "").replace("_OFF", "")

                if "ON" in command and not appliance_status[appliance_name]:
                    print(f"Command: {command}")
                    arduino.write((command + "\n").encode())
                    appliance_status[appliance_name] = True
                    speak(f"{appliance_name} turned on")
                    log_to_csv(appliance_name, "on")  # Log to CSV

                elif "OFF" in command and appliance_status[appliance_name]:
                    print(f"Command: {command}")
                    arduino.write((command + "\n").encode())
                    appliance_status[appliance_name] = False
                    speak(f"{appliance_name} turned off")
                    log_to_csv(appliance_name, "off")  # Log to CSV

                last_gesture = None  # Reset after execution
        else:
            last_gesture = command
            gesture_start_time = current_time

# Open camera
cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb_frame)

    if result.multi_hand_landmarks:
        for hand, hand_label in zip(result.multi_hand_landmarks, result.multi_handedness):
            label = hand_label.classification[0].label
            detect_gesture(hand, label)

            # Draw colorful hand skeleton
            mp_draw.draw_landmarks(
                frame, hand, mp_hands.HAND_CONNECTIONS,
                mp_drawing_styles.get_default_hand_landmarks_style(),
                mp_drawing_styles.get_default_hand_connections_style()
            )

    cv2.imshow("Hand Gesture Control", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
arduino.close()