import tkinter as tk
from tkinter import ttk, messagebox
import subprocess  # Import subprocess to run Python files
import threading
import serial  # Import serial library for Arduino connection
import serial.tools.list_ports
from PIL import Image, ImageTk  # Import PIL for image handling

# Main Application Class
class SmartHomeApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Wireless Automation and Security for Smart Spaces")
        self.geometry("1470x810")
        self.configure(bg="#1e1e1e")  # Dark theme

        # Create Tab View
        self.tab_control = ttk.Notebook(self)
        
        self.control_panel = ttk.Frame(self.tab_control)
        self.security_tab = ttk.Frame(self.tab_control)
       

        self.tab_control.add(self.control_panel, text="🏠 Control Panel")
        self.tab_control.add(self.security_tab, text="🔒 Security")
        

        self.tab_control.pack(expand=True, fill="both", padx=20, pady=20)

        # Initialize Tabs
        self.create_control_panel()
        self.create_security_tab()
        

    # -------------------- Tab 1: Control Panel --------------------
    def create_control_panel(self):
        label = tk.Label(self.control_panel,
        text="Wireless Automation and Security for Smart Spaces",
        font=("Palatino", 32, "bold italic"),  # Refined font choice
        fg="black",  # Light, sophisticated grey
        bg="#f0e2d1",  
        padx=30,  # Added padding for visual breathing room
        pady=25,
        relief=tk.RAISED, # subtle 3D effect.
        borderwidth=3,
        highlightbackground="#555555",
        highlightcolor="#555555"
)
        label.pack(pady=30, padx=20, fill=tk.X)

        # Device Buttons with Icons
        devices = [
            ("🎤 Voice Control", "speech_rec_fin_with_talkback.py", "voice_icon.jpeg"),
            ("✋ Intrusion Detection", "camra_based_IDS.py", "vir_btn.jpg"),
            ("🔋 Show Power Consumption", "power_consumption.py", "consumption_power.jpeg"),
            ("🖲️ Virtual Button", "virtual_button.py", "gesture_control.webp")
        ]

        button_frame = tk.Frame(self.control_panel, bg="#f2ca99")
        button_frame.pack(pady="1", padx="1")

        for i, (name, file_name, image_path) in enumerate(devices):
            try:
                img = Image.open(image_path)
                img = img.resize((500, 200), Image.LANCZOS)
                img_tk = ImageTk.PhotoImage(img)
            except FileNotFoundError:
                img_tk = None

            btn = tk.Button(
                button_frame,
                text=name,
                font=("Arial", 14, "bold"),
                bg="#007ACC",
                fg="black",
                width=80,
                height=13,
                relief="groove",
                compound=tk.TOP,
                image=img_tk,
                command=lambda f=file_name: self.open_python_file(f),
            )
            btn.image = img_tk
            btn.grid(row=i//2, column=i%2, padx=20, pady=10)

        # System Status
        self.status_label = tk.Label(self.control_panel, text="🔴 System Not Connected", font=("Arial", 14, "bold"), fg="red", bg="#2b2b2b")
        self.status_label.pack(pady=20)

        self.check_arduino_connection()

    def check_arduino_connection(self):
        """Check if Arduino is connected and update the status label."""
        try:
            arduino = serial.Serial('/dev/cu.usbserial-0001', 9600, timeout=1)
            arduino.close()
            self.status_label.config(text="✅ System Connected", fg="green")
        except serial.SerialException:
            self.status_label.config(text="🔴 System Not Connected", fg="red")

        self.after(2000, self.check_arduino_connection)

    # -------------------- Tab 2: Security --------------------
    def create_security_tab(self):
        label = tk.Label(self.security_tab, text="Face Registration For Security",
        font=("Palatino", 32, "bold italic"),
        fg="black",
        bg="#f0e2d1",
        padx=30,
        pady=25,
        relief=tk.RAISED,
        borderwidth=3,
        highlightbackground="#555555",
        highlightcolor="#555555")
        label.pack(pady=30, padx=20, fill=tk.X)

        # Register Face Button with Image
        try:
            register_img = Image.open("register_face.webp")  # Replace with your image path
            register_img = register_img.resize((500, 200), Image.LANCZOS) #customizable dimensions
            register_img_tk = ImageTk.PhotoImage(register_img)
        except FileNotFoundError:
            register_img_tk = None

        self.register_button = tk.Button(
            self.security_tab,
            text="Register for faces",
            font=("Arial", 14, "bold"),
            bg="#ed8a11",
            fg="black",
            width=10,
            height=3,
            compound=tk.TOP,
            image=register_img_tk,
            command=self.open_face_register
        )
        self.register_button.image = register_img_tk
        self.register_button.pack(pady=20)

        # Manage Face Button with Image
        try:
            manage_img = Image.open("manage_face.png")  # Replace with your image path
            manage_img = manage_img.resize((500, 200), Image.LANCZOS) #customizable dimensions
            manage_img_tk = ImageTk.PhotoImage(manage_img)
        except FileNotFoundError:
            manage_img_tk = None

        self.manage_face_button = tk.Button(
            self.security_tab,
            text="Manage Faces",
            font=("Arial", 14, "bold"),
            bg="#ed8a11",
            fg="black",
            width=20,
            height=3,
            compound=tk.TOP,
            image=manage_img_tk,
            command=self.open_manage_face
        )
        self.manage_face_button.image = manage_img_tk
        self.manage_face_button.pack(pady=20)

    # -------------------- Functions --------------------
    def open_face_register(self):
        """Open the face_register.py file."""
        try:
            subprocess.run(["/usr/local/bin/python3", "face_register.py"], check=True)
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Error", f"Failed to open face_register.py: {e}")
        except FileNotFoundError:
            messagebox.showerror("Error", "File face_register.py not found!")

    def open_manage_face(self):
        """Open the Manage Face directory."""
        try:
            subprocess.run(["open", "/Users/ajay/python/smart_automation/faces/"], check=True)
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Error", f"Failed to open directory: {e}")

    def open_python_file(self, file_name):
        """Function to open the specified Python file using subprocess."""
        try:
            subprocess.run(["/usr/local/bin/python3", file_name], check=True)
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Error", f"Failed to open {file_name}: {e}")
        except FileNotFoundError:
            messagebox.showerror("Error", f"File {file_name} not found!")

# Run Application
if __name__ == "__main__":
    app = SmartHomeApp()
    app.mainloop()