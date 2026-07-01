import serial
import pygame
import tkinter as tk
from tkinter import ttk
from threading import Thread

# Initialize pygame for audio playback
pygame.mixer.init()

# Replace with the actual path to your alarm.mp3 file
ALARM_SOUND_PATH = "alarm.mp3"  # <<< CHANGE THIS TO YOUR FILE PATH

# Initialize Serial communication (Update COM port as needed)
ser = serial.Serial("/dev/cu.usbserial-10", 9600)  # Change to your Arduino's port

# Global variable to track system status
system_on = False

def play_alarm():
    """Function to play alarm sound"""
    if not pygame.mixer.music.get_busy():  # Prevent multiple instances
        pygame.mixer.music.load(ALARM_SOUND_PATH)
        pygame.mixer.music.play(-1)  # Loop until stopped

def stop_alarm():
    """Function to stop alarm"""
    pygame.mixer.music.stop()

def check_intrusion():
    """Continuously reads from the sensor and plays alarm if motion is detected"""
    global system_on
    while system_on:
        if ser.in_waiting > 0:
            data = ser.readline().decode().strip()
            if data == "MOTION DETECTED" and system_on:
                play_alarm()

def toggle_system(state):
    """Function to turn intrusion detection ON or OFF"""
    global system_on
    if state == "ON":
        system_on = True
        status_label.config(text="System ON 🟢", foreground="green")
        Thread(target=check_intrusion, daemon=True).start()
    else:
        system_on = False
        status_label.config(text="System OFF 🔴", foreground="red")
        stop_alarm()  # Stop alarm when system is turned OFF

# Create GUI
root = tk.Tk()
root.title("Intrusion Detection System")
root.geometry("350x200")
root.configure(bg="#222")  # Dark Background

# Custom Styling
style = ttk.Style()
style.configure("TButton", font=("Arial", 14), padding=10)
style.map("TButton", background=[("active", "#444")])

# Status Label
status_label = tk.Label(root, text="System OFF 🔴", font=("Arial", 16), fg="red", bg="#222")
status_label.pack(pady=10)

# ON Button
btn_on = ttk.Button(root, text="ON", command=lambda: toggle_system("ON"), style="TButton")
btn_on.pack(pady=10)

# OFF Button
btn_off = ttk.Button(root, text="OFF", command=lambda: toggle_system("OFF"), style="TButton")
btn_off.pack(pady=10)

# Run the GUI
root.mainloop()
