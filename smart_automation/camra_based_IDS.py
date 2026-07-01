import cv2
import time
import requests
import logging
from datetime import datetime
from twilio.rest import Client
import threading
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from PIL import Image, ImageTk
import os

class CameraIntrusionDetectionSystem:
    def __init__(self, gui_callback=None):
        self.camera = None
        self.last_call_time = 0
        self.last_message_time = 0
        self.alert_count = 0
        self.system_status = "initializing"
        self.motion_detected = False
        self.system_online = False
        self.last_frame = None
        self.motion_threshold = 1000
        self.monitoring_active = False
        self.gui_callback = gui_callback
        
        # Your Twilio Credentials
        self.TWILIO_ACCOUNT_SID = 'ACc827e50bc294b2aa514f2b6aff657169'
        self.TWILIO_AUTH_TOKEN = 'fd722de5b2c6a128f52f9bb7e9a15d99'
        self.TWILIO_PHONE_NUMBER = '+12244962516'
        self.YOUR_PHONE_NUMBER = '+918788289605'
        
        # Your Telegram Credentials
        self.TELEGRAM_BOT_TOKEN = '8479351748:AAGEr57CURp59s_I7oCB8ZFDkZpsxZFe65s'
        self.TELEGRAM_CHAT_ID = '1572353912'
        
        # Alert Settings
        self.CALL_COOLDOWN = 300
        self.MESSAGE_COOLDOWN = 60
        self.MOTION_COOLDOWN = 30
        
        # Initialize Twilio client
        self.twilio_client = Client(self.TWILIO_ACCOUNT_SID, self.TWILIO_AUTH_TOKEN)
        
        # Setup logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        
        self.log_to_gui("🚀 Camera Intrusion Detection System Initialized")
        self.log_to_gui(f"📞 Twilio: {self.TWILIO_PHONE_NUMBER} → {self.YOUR_PHONE_NUMBER}")
        self.log_to_gui(f"💬 Telegram: Chat ID {self.TELEGRAM_CHAT_ID}")
    
    def log_to_gui(self, message):
        """Send log messages to GUI"""
        self.logger.info(message)
        if self.gui_callback:
            self.gui_callback(message)
    
    def connect_camera(self):
        """Connect to laptop camera"""
        try:
            self.log_to_gui("🔌 Connecting to laptop camera...")
            self.camera = cv2.VideoCapture(0)
            
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            if self.camera.isOpened():
                self.system_online = True
                self.system_status = "monitoring"
                self.log_to_gui("✅ Camera connected successfully!")
                return True
            else:
                self.log_to_gui("❌ Failed to open camera")
                return False
                
        except Exception as e:
            self.log_to_gui(f"❌ Camera connection failed: {e}")
            self.system_status = "disconnected"
            return False
    
    def detect_motion(self, frame):
        """Detect motion in the frame"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (21, 21), 0)
            
            if self.last_frame is None:
                self.last_frame = gray
                return False, None
            
            frame_delta = cv2.absdiff(self.last_frame, gray)
            thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)[1]
            thresh = cv2.dilate(thresh, None, iterations=2)
            
            contours, _ = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            motion_detected = False
            max_area = 0
            motion_bbox = None
            
            for contour in contours:
                if cv2.contourArea(contour) < self.motion_threshold:
                    continue
                
                motion_detected = True
                area = cv2.contourArea(contour)
                if area > max_area:
                    max_area = area
                    (x, y, w, h) = cv2.boundingRect(contour)
                    motion_bbox = (x, y, x + w, y + h)
            
            self.last_frame = gray
            return motion_detected, motion_bbox
            
        except Exception as e:
            self.log_to_gui(f"❌ Motion detection error: {e}")
            return False, None
    
    def make_emergency_call(self):
        """Make emergency phone call"""
        current_time = time.time()
        
        if current_time - self.last_call_time < self.CALL_COOLDOWN:
            self.log_to_gui("📞 Call cooldown active - skipping call")
            return False
        
        try:
            self.log_to_gui("📞 Making emergency call to +918788289605...")
            
            call = self.twilio_client.calls.create(
                twiml=f'''
                <Response>
                    <Say voice="alice" loop="2">
                        EMERGENCY! INTRUSION ALERT! Motion detected in camera view! 
                        Security breach detected at your property! Immediate attention required!
                        This is security alert number {self.alert_count}.
                        I repeat: Motion detected in security camera! Check immediately!
                    </Say>
                </Response>
                ''',
                to=self.YOUR_PHONE_NUMBER,
                from_=self.TWILIO_PHONE_NUMBER,
                timeout=30
            )
            
            self.last_call_time = current_time
            self.log_to_gui(f"✅ Call initiated to your phone: {call.sid}")
            return True
            
        except Exception as e:
            self.log_to_gui(f"❌ Call failed: {e}")
            return False
    
    def send_telegram_alert(self, frame=None):
        """Send Telegram alert"""
        current_time = time.time()
        
        if current_time - self.last_message_time < self.MESSAGE_COOLDOWN:
            return False
        
        try:
            message = self.format_telegram_message()
            
            if frame is not None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"motion_alert_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                
                url = f"https://api.telegram.org/bot{self.TELEGRAM_BOT_TOKEN}/sendPhoto"
                files = {'photo': open(filename, 'rb')}
                data = {
                    'chat_id': self.TELEGRAM_CHAT_ID,
                    'caption': message,
                    'parse_mode': 'HTML'
                }
                
                response = requests.post(url, files=files, data=data, timeout=10)
                files['photo'].close()
                os.remove(filename)
            else:
                url = f"https://api.telegram.org/bot{self.TELEGRAM_BOT_TOKEN}/sendMessage"
                payload = {
                    'chat_id': self.TELEGRAM_CHAT_ID,
                    'text': message,
                    'parse_mode': 'HTML'
                }
                response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                self.last_message_time = current_time
                self.log_to_gui("✅ Telegram alert sent to @Autocall8788bot")
                return True
            else:
                self.log_to_gui(f"❌ Telegram API error: {response.text}")
                
        except Exception as e:
            self.log_to_gui(f"❌ Telegram failed: {e}")
            
        return False
    
    def format_telegram_message(self):
        """Format Telegram message"""
        status_emoji = "🔴" if self.motion_detected else "🟢"
        alert_status = "MOTION DETECTED" if self.motion_detected else "Monitoring"
        call_status = "ACTIVATED" if self.motion_detected else "Standby"
        
        return f"""
{status_emoji} <b>CAMERA SECURITY ALERT - AUTOCALL8788BOT</b> {status_emoji}

🚨 <b>Status:</b> {alert_status}
🔢 <b>Alert #:</b> {self.alert_count}
🕒 <b>Time:</b> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
📞 <b>Call:</b> {call_status}
📷 <b>Camera:</b> Laptop Webcam
👤 <b>Bot:</b> @Autocall8788bot

{'⚠️ <i>EMERGENCY: Motion detected in camera view! Phone call activated!</i>' if self.motion_detected else 'ℹ️ <i>Camera monitoring active</i>'}

<code>System: {'🚨 ACTIVE ALERT' if self.motion_detected else '🟢 Monitoring'}</code>
"""
    
    def send_startup_alerts(self):
        """Send startup notifications"""
        startup_msg = """
🎉 <b>Autocall8788 Camera Security System ONLINE</b>

✅ <b>Twilio:</b> Connected (+12244962516)
✅ <b>Telegram:</b> Connected (@Autocall8788bot)
✅ <b>Camera:</b> Connected and monitoring
✅ <b>Motion Detection:</b> Active
🎥 <b>Source:</b> Laptop Webcam

<code>Camera system ready to protect your property!</code>
"""
        try:
            url = f"https://api.telegram.org/bot{self.TELEGRAM_BOT_TOKEN}/sendMessage"
            payload = {
                'chat_id': self.TELEGRAM_CHAT_ID,
                'text': startup_msg,
                'parse_mode': 'HTML'
            }
            response = requests.post(url, json=payload)
            if response.status_code == 200:
                self.log_to_gui("✅ Startup alert sent to Telegram")
        except Exception as e:
            self.log_to_gui(f"❌ Startup alert failed: {e}")
    
    def trigger_intrusion_alert(self, frame):
        """Trigger full intrusion alert"""
        self.alert_count += 1
        self.motion_detected = True
        
        self.log_to_gui(f"🚨 MOTION DETECTED ALERT! Alert count: {self.alert_count}")
        
        telegram_sent = self.send_telegram_alert(frame)
        call_made = self.make_emergency_call()
        
        if telegram_sent and call_made:
            self.log_to_gui("✅ Full alert activated: Call + Telegram Message with Image")
        elif telegram_sent:
            self.log_to_gui("✅ Telegram message with image sent, call in cooldown")
        elif call_made:
            self.log_to_gui("✅ Call made, Telegram in cooldown")
        else:
            self.log_to_gui("❌ Both alert methods failed or in cooldown")
    
    def draw_motion_bbox(self, frame, bbox):
        """Draw bounding box around motion area"""
        if bbox:
            x1, y1, x2, y2 = bbox
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.putText(frame, "MOTION DETECTED", (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        return frame

    def start_monitoring(self):
        """Start camera monitoring"""
        self.log_to_gui("🔧 Starting camera monitoring...")
        
        if not self.connect_camera():
            self.log_to_gui("❌ Failed to connect to camera")
            return False
        
        self.monitoring_active = True
        self.send_startup_alerts()
        self.log_to_gui("🎯 Camera monitoring started!")
        
        def monitoring_loop():
            last_motion_time = 0
            
            try:
                while self.monitoring_active:
                    ret, frame = self.camera.read()
                    if not ret:
                        self.log_to_gui("❌ Failed to grab frame")
                        break
                    
                    motion_detected, motion_bbox = self.detect_motion(frame)
                    
                    current_time = time.time()
                    
                    if motion_detected:
                        frame = self.draw_motion_bbox(frame, motion_bbox)
                        
                        if current_time - last_motion_time > self.MOTION_COOLDOWN:
                            self.trigger_intrusion_alert(frame.copy())
                            last_motion_time = current_time
                    
                    # Convert frame for GUI display
                    if hasattr(self, 'update_camera_display'):
                        self.update_camera_display(frame)
                    
                    time.sleep(0.033)
                    
            except Exception as e:
                self.log_to_gui(f"❌ Monitoring error: {e}")
        
        # Start monitoring in separate thread
        self.monitor_thread = threading.Thread(target=monitoring_loop, daemon=True)
        self.monitor_thread.start()
        return True
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        self.monitoring_active = False
        if self.camera:
            self.camera.release()
        self.system_status = "stopped"
        self.log_to_gui("🛑 Camera monitoring stopped")


class SecuritySystemGUI:
    def __init__(self, root):
        self.root = root
        self.system = None
        self.camera_label = None
        self.setup_gui()
        
    def setup_gui(self):
        """Setup the GUI interface"""
        self.root.title("🎥 Camera Intrusion Detection System")
        self.root.geometry("1000x700")
        self.root.configure(bg='#2c3e50')
        
        # Create main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = tk.Label(header_frame, 
                             text="🚀 Camera Intrusion Detection System", 
                             font=('Arial', 16, 'bold'),
                             fg='white', bg='#2c3e50')
        title_label.pack(pady=10)
        
        # Create left and right frames
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Camera display
        camera_frame = ttk.LabelFrame(left_frame, text="📷 Camera Feed", padding=10)
        camera_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.camera_label = tk.Label(camera_frame, text="Camera Feed\n[Not Started]", 
                                   bg='black', fg='white', font=('Arial', 12))
        self.camera_label.pack(fill=tk.BOTH, expand=True)
        
        # Control buttons
        control_frame = ttk.Frame(left_frame)
        control_frame.pack(fill=tk.X, pady=5)
        
        self.start_btn = tk.Button(control_frame, text="▶️ Start Monitoring", 
                                 command=self.start_monitoring,
                                 font=('Arial', 10, 'bold'), bg='#27ae60', fg='white',
                                 width=15, height=2)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = tk.Button(control_frame, text="⏹️ Stop Monitoring", 
                                command=self.stop_monitoring,
                                font=('Arial', 10, 'bold'), bg='#e74c3c', fg='white',
                                width=15, height=2, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.test_btn = tk.Button(control_frame, text="🧪 Test Telegram", 
                                command=self.test_telegram,
                                font=('Arial', 10), bg='#3498db', fg='white',
                                width=15, height=2)
        self.test_btn.pack(side=tk.LEFT, padx=5)
        
        # System status
        status_frame = ttk.LabelFrame(right_frame, text="📊 System Status", padding=10)
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_text = scrolledtext.ScrolledText(status_frame, height=12, width=50,
                                                   font=('Consolas', 9))
        self.status_text.pack(fill=tk.BOTH, expand=True)
        self.status_text.config(state=tk.DISABLED)
        
        # Settings frame
        settings_frame = ttk.LabelFrame(right_frame, text="⚙️ Settings", padding=10)
        settings_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Sensitivity control
        sensitivity_frame = ttk.Frame(settings_frame)
        sensitivity_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(sensitivity_frame, text="Motion Sensitivity:", 
                font=('Arial', 9)).pack(side=tk.LEFT)
        
        self.sensitivity_var = tk.IntVar(value=1000)
        sensitivity_scale = tk.Scale(sensitivity_frame, from_=500, to=5000, 
                                   orient=tk.HORIZONTAL, variable=self.sensitivity_var,
                                   length=200, showvalue=True)
        sensitivity_scale.pack(side=tk.LEFT, padx=10)
        
        tk.Button(sensitivity_frame, text="Apply", 
                 command=self.update_sensitivity,
                 bg='#f39c12', fg='white').pack(side=tk.LEFT)
        
        # Alert statistics
        stats_frame = ttk.LabelFrame(right_frame, text="📈 Alert Statistics", padding=10)
        stats_frame.pack(fill=tk.X)
        
        self.stats_text = tk.Text(stats_frame, height=6, width=50, font=('Consolas', 9))
        self.stats_text.pack(fill=tk.BOTH, expand=True)
        self.update_stats()
        
        # Initialize system
        self.initialize_system()
        
    def initialize_system(self):
        """Initialize the security system"""
        self.system = CameraIntrusionDetectionSystem(gui_callback=self.log_message)
        self.system.update_camera_display = self.update_camera_display
        self.log_message("🤖 System initialized with your credentials")
        self.log_message(f"📞 Twilio: {self.system.TWILIO_PHONE_NUMBER}")
        self.log_message(f"💬 Telegram: Chat ID {self.system.TELEGRAM_CHAT_ID}")
        
    def log_message(self, message):
        """Add message to status log"""
        self.status_text.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.status_text.see(tk.END)
        self.status_text.config(state=tk.DISABLED)
        
        # Update statistics
        self.update_stats()
        
    def update_camera_display(self, frame):
        """Update camera display in GUI"""
        try:
            # Resize frame for display
            frame = cv2.resize(frame, (640, 480))
            
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Convert to ImageTk format
            img = Image.fromarray(rgb_frame)
            imgtk = ImageTk.PhotoImage(image=img)
            
            # Update label
            self.camera_label.configure(image=imgtk)
            self.camera_label.image = imgtk
            
        except Exception as e:
            print(f"Camera display error: {e}")
    
    def start_monitoring(self):
        """Start the monitoring system"""
        try:
            self.system.motion_threshold = self.sensitivity_var.get()
            
            if self.system.start_monitoring():
                self.start_btn.config(state=tk.DISABLED, bg='#7f8c8d')
                self.stop_btn.config(state=tk.NORMAL, bg='#e74c3c')
                self.log_message("✅ Monitoring started successfully!")
            else:
                messagebox.showerror("Error", "Failed to start monitoring!")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start monitoring: {e}")
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        try:
            self.system.stop_monitoring()
            self.start_btn.config(state=tk.NORMAL, bg='#27ae60')
            self.stop_btn.config(state=tk.DISABLED, bg='#7f8c8d')
            
            # Clear camera display
            self.camera_label.configure(image='', text="Camera Feed\n[Stopped]")
            self.log_message("🛑 Monitoring stopped")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop monitoring: {e}")
    
    def test_telegram(self):
        """Test Telegram messaging"""
        try:
            self.log_message("🧪 Testing Telegram message...")
            if self.system.send_telegram_alert():
                self.log_message("✅ Telegram test successful!")
            else:
                self.log_message("❌ Telegram test failed!")
        except Exception as e:
            self.log_message(f"❌ Telegram test error: {e}")
    
    def update_sensitivity(self):
        """Update motion sensitivity"""
        new_sensitivity = self.sensitivity_var.get()
        self.system.motion_threshold = new_sensitivity
        self.log_message(f"🔧 Motion sensitivity updated to: {new_sensitivity}")
    
    def update_stats(self):
        """Update statistics display"""
        if not self.system:
            return
            
        stats = f"""
┌──────────────────────────────┐
│        SYSTEM STATISTICS     │
├──────────────────────────────┤
│ Total Alerts:    {self.system.alert_count:>8}  │
│ System Status:   {self.system.system_status:>8}  │
│ Camera Status:   {'Online' if self.system.system_online else 'Offline':>8}  │
│ Motion Detected: {'Yes' if self.system.motion_detected else 'No':>8}  │
│ Monitoring:      {'Active' if self.system.monitoring_active else 'Inactive':>8}  │
│ Sensitivity:     {self.system.motion_threshold:>8}  │
└──────────────────────────────┘

Last Call: {time.strftime('%H:%M:%S', time.localtime(self.system.last_call_time))}
Last Message: {time.strftime('%H:%M:%S', time.localtime(self.system.last_message_time))}
"""
        
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(1.0, stats)
        self.stats_text.config(state=tk.DISABLED)
        
        # Schedule next update
        self.root.after(1000, self.update_stats)
    
    def on_closing(self):
        """Handle application closing"""
        if self.system and self.system.monitoring_active:
            if messagebox.askokcancel("Quit", "Monitoring is active. Are you sure you want to quit?"):
                self.system.stop_monitoring()
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """Main function to run the GUI application"""
    root = tk.Tk()
    app = SecuritySystemGUI(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Center the window
    root.eval('tk::PlaceWindow . center')
    
    root.mainloop()


if __name__ == "__main__":
    main()