import tkinter as tk
import speech_recognition as sr
import serial
import sounddevice as sd
import numpy as np
import pyttsx3
import sys
import csv
from datetime import datetime

# Initialize serial communication with Arduino
arduino = serial.Serial('/dev/cu.usbserial-0001', 9600)  # Replace with your Arduino port

# Initialize recognizer class (for recognizing speech)
recognizer = sr.Recognizer()

# Initialize pyttsx3 engine for text-to-speech
try:
    engine = pyttsx3.init()
except Exception as e:
    print("pyttsx3 initialization failed. Text-to-speech will not work.")
    engine = None

# Initialize appliance states
appliance_states = {
    'light': False,  # False means off, True means on
    'fan': False,
    'tv': False,
    'refrigerator': False
}

# Define power consumption for each appliance (in watts)
appliance_power = {
    'light': 10,    # Example: 10 watts
    'fan': 50,      # Example: 50 watts
    'tv': 100,      # Example: 100 watts
    'refrigerator': 200  # Example: 200 watts
}

# CSV file setup
csv_file = "power_consumption_log.csv"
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

# Function to play a welcome message
def welcome_message():
    welcome_text = "Welcome to Smart Home Automation. You can now control your appliances using voice commands."
    if engine:
        engine.say(welcome_text)
        engine.runAndWait()
    else:
        print(welcome_text)

# Function to record audio using sounddevice
def record_audio():
    fs = 16000  # Sample rate
    duration = 3  # Duration of the recording in seconds

    # Update the GUI to show that the computer is listening
    listening_status.set("Listening...")
    root.update()  # Force update the GUI

    print("Recording...")
    # Record audio from microphone
    audio_data = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()  # Wait until the recording is finished
    print("Recording complete.")

    # Reset the listening status
    listening_status.set("")
    root.update()  # Force update the GUI

    return audio_data

# Function to recognize speech from audio data
def recognize_speech_from_audio(audio_data):
    # Convert the audio data (NumPy array) to a format SpeechRecognition can process
    audio = sr.AudioData(audio_data.tobytes(), 16000, 2)
    print("Recognizing...")
    try:
        # Recognize speech using Google's speech recognition
        command = recognizer.recognize_google(audio).lower()
        print("You said:", command)
        return command
    except sr.UnknownValueError:
        print("Sorry, I could not understand your command.")
        return None
    except sr.RequestError as e:
        print("Could not request results; {0}".format(e))
        return None

# Function to update the GUI with the current appliance states
def update_gui():
    light_status.set("Light: ON" if appliance_states['light'] else "Light: OFF")
    fan_status.set("Fan: ON" if appliance_states['fan'] else "Fan: OFF")
    tv_status.set("TV: ON" if appliance_states['tv'] else "TV: OFF")
    refrigerator_status.set("Refrigerator: ON" if appliance_states['refrigerator'] else "Refrigerator: OFF")
    root.after(1000, update_gui)  # Update the GUI every second

# Function to process speech and send commands to Arduino
def voice_control():
    audio_data = record_audio()
    command = recognize_speech_from_audio(audio_data)

    if command:
        response = ""
        # Check for exit command
        if 'exit' in command:
            response = "Exiting the system. Goodbye!"
            if engine:
                engine.say(response)
                engine.runAndWait()
            root.destroy()  # Close the GUI
            sys.exit()  # Exit the program

        # Check if the command is related to turning appliances on/off
        if 'on' in command or 'turn on' in command:
            if 'light' in command:
                if not appliance_states['light']:
                    arduino.write(b'1')  # Turn on light
                    appliance_states['light'] = True
                    response = "Light turned ON"
                    log_to_csv('light', 'on')  # Log to CSV
                else:
                    response = "The light is already turned on."
            elif 'fan' in command:
                if not appliance_states['fan']:
                    arduino.write(b'2')  # Turn on fan
                    appliance_states['fan'] = True
                    response = "Fan turned ON"
                    log_to_csv('fan', 'on')  # Log to CSV
                else:
                    response = "The fan is already turned on."
            elif 'tv' in command:
                if not appliance_states['tv']:
                    arduino.write(b'3')  # Turn on television
                    appliance_states['tv'] = True
                    response = "Television turned ON"
                    log_to_csv('tv', 'on')  # Log to CSV
                else:
                    response = "The television is already turned on."
            elif 'refrigerator' in command:
                if not appliance_states['refrigerator']:
                    arduino.write(b'4')  # Turn on refrigerator
                    appliance_states['refrigerator'] = True
                    response = "Refrigerator turned ON"
                    log_to_csv('refrigerator', 'on')  # Log to CSV
                else:
                    response = "The refrigerator is already turned on."
            else:
                response = "Unrecognized appliance"
        elif 'of' in command or 'turn off' in command:
            if 'light' in command:
                if appliance_states['light']:
                    arduino.write(b'5')  # Turn off light
                    appliance_states['light'] = False
                    response = "Light turned OFF"
                    log_to_csv('light', 'off')  # Log to CSV
                else:
                    response = "The light is already turned off."
            elif 'fan' in command:
                if appliance_states['fan']:
                    arduino.write(b'6')  # Turn off fan
                    appliance_states['fan'] = False
                    response = "Fan turned OFF"
                    log_to_csv('fan', 'off')  # Log to CSV
                else:
                    response = "The fan is already turned off."
            elif 'tv' in command:
                if appliance_states['tv']:
                    arduino.write(b'7')  # Turn off television
                    appliance_states['tv'] = False
                    response = "Television turned OFF"
                    log_to_csv('tv', 'off')  # Log to CSV
                else:
                    response = "The television is already turned off."
            elif 'refrigerator' in command:
                if appliance_states['refrigerator']:
                    arduino.write(b'8')  # Turn off refrigerator
                    appliance_states['refrigerator'] = False
                    response = "Refrigerator turned OFF"
                    log_to_csv('refrigerator', 'off')  # Log to CSV
                else:
                    response = "The refrigerator is already turned off."
            else:
                response = "Unrecognized appliance"
        else:
            response = "Unrecognized command"

        # Speak the response using pyttsx3 or print it
        if engine:
            engine.say(response)
            engine.runAndWait()
        else:
            print(response)

# Function to exit the program
def exit_program():
    if engine:
        engine.say("Exiting the system. Goodbye!")
        engine.runAndWait()
    root.destroy()
    sys.exit()

# Create the main GUI window
root = tk.Tk()
root.title("Appliance Status")

# Create StringVar objects to hold the status of each appliance
light_status = tk.StringVar()
fan_status = tk.StringVar()
tv_status = tk.StringVar()
refrigerator_status = tk.StringVar()
listening_status = tk.StringVar()  # New StringVar for listening status

# Initialize the status labels
light_label = tk.Label(root, textvariable=light_status, font=("Arial", 16))
light_label.pack(pady=10)

fan_label = tk.Label(root, textvariable=fan_status, font=("Arial", 16))
fan_label.pack(pady=10)

tv_label = tk.Label(root, textvariable=tv_status, font=("Arial", 16))
tv_label.pack(pady=10)

refrigerator_label = tk.Label(root, textvariable=refrigerator_status, font=("Arial", 16))
refrigerator_label.pack(pady=10)

# Add a label to show the listening status
listening_label = tk.Label(root, textvariable=listening_status, font=("Arial", 16), fg="red")
listening_label.pack(pady=10)

# Add an Exit button
exit_button = tk.Button(root, text="Exit", command=exit_program, font=("Arial", 16))
exit_button.pack(pady=20)

# Play the welcome message when the program starts
welcome_message()

# Start the GUI update loop
update_gui()

# Continuously listen for voice commands
def listen_for_commands():
    voice_control()
    root.after(1000, listen_for_commands)  # Check for commands every second

# Start listening for commands
listen_for_commands()

# Start the GUI event loop
root.mainloop()