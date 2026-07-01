import cv2
import mediapipe as mp
import serial
import time
import numpy as np


# 2,3,4,5 DIGITAL PIN

# Initialize serial communication with Arduino
arduino = serial.Serial('/dev/cu.usbserial-0001', 9600)  # Change to the correct port
time.sleep(2)

# Initialize MediaPipe Hand Tracking
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles  # For better visualization
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)

# Start webcam
cap = cv2.VideoCapture(0)

# Initialize button positions (set after frame dimensions are known)
buttons = {}
button_states = {}
button_pressed = {}
exit_button = None

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)  # Flip for better interaction
    h, w, c = frame.shape

    # Initialize button positions only once after frame dimensions are known
    if not buttons:
        button_size = 150  # Increased size
        spacing = 30       # Increased spacing
        y_position = 50    # Fixed y position for upper right corner

        buttons = {
            "Light1": (w - button_size - spacing, y_position, w - spacing, y_position + button_size),
            "Light2": (w - 2 * (button_size + spacing), y_position, w - button_size - 2 * spacing, y_position + button_size),
            "Light3": (w - 3 * (button_size + spacing), y_position, w - 2 * button_size - 3 * spacing, y_position + button_size),
            "Light4": (w - 4 * (button_size + spacing), y_position, w - 3 * button_size - 4 * spacing, y_position + button_size)
        }

        button_states = {key: False for key in buttons}  # Store button states
        button_pressed = {key: False for key in buttons}  # Track whether button is currently pressed

        # Exit button at the upper left corner
        exit_button = (50, 50, 200, 150)

    # Convert to RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)

    # Draw buttons
    for key, (x1, y1, x2, y2) in buttons.items():
        color = (0, 255, 0) if not button_states[key] else (0, 0, 255)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, -1)
        cv2.putText(frame, key, (x1 + 30, y1 + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    # Draw exit button (now in the upper left corner)
    cv2.rectangle(frame, (exit_button[0], exit_button[1]), (exit_button[2], exit_button[3]), (0, 0, 255), -1)
    cv2.putText(frame, "Exit", (exit_button[0] + 40, exit_button[1] + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)

    finger_was_on_button = False  # Track if the finger was detected over a button

    # Hand detection
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # Draw hand landmarks and connections
            mp_draw.draw_landmarks(
                frame, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                mp_drawing_styles.get_default_hand_landmarks_style(),  # Enhanced landmark style
                mp_drawing_styles.get_default_hand_connections_style()  # Enhanced connection style
            )

            # Get index finger tip position
            index_finger = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            index_x, index_y = int(index_finger.x * w), int(index_finger.y * h)

            cv2.circle(frame, (index_x, index_y), 10, (255, 0, 0), -1)  # Draw circle at index finger tip

            # Check if index finger is over a button
            for key, (x1, y1, x2, y2) in buttons.items():
                if x1 < index_x < x2 and y1 < index_y < y2:
                    if not button_pressed[key]:  # Only toggle if finger was lifted before
                        button_states[key] = not button_states[key]
                        arduino.write(f"{key[-1]}{int(button_states[key])}\n".encode())  # Send light control signal
                        button_pressed[key] = True  # Mark button as pressed
                    finger_was_on_button = True

            # Check if index finger is over the exit button
            if exit_button[0] < index_x < exit_button[2] and exit_button[1] < index_y < exit_button[3]:
                if not button_pressed.get("Exit", False):
                    button_pressed["Exit"] = True
                    cap.release()
                    cv2.destroyAllWindows()
                    arduino.close()
                    exit()  # Terminate the program

    # Reset button press state when finger is lifted
    if not finger_was_on_button:
        for key in button_pressed:
            button_pressed[key] = False

    # Show frame
    cv2.imshow("Hand Gesture Control", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
arduino.close()
