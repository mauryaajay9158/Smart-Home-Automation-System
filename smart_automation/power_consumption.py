import pandas as pd
import tkinter as tk
from tkinter import ttk
import subprocess  # Import subprocess to run external scripts

# Load the CSV file
csv_file_path = "power_consumption_log.csv"  # Replace with your CSV file path
df = pd.read_csv(csv_file_path)

# Convert timestamp to datetime
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Ensure data is sorted by timestamp
df = df.sort_values(by=['timestamp'])

# Per unit electricity cost (1 kWh = 1 unit)
unit_rate = 7  # ₹7 per unit

# Initialize dictionary to store total energy consumption
total_energy = {}

# Initialize dictionaries to store monthly and yearly energy consumption
monthly_energy = {}
yearly_energy = {}

# Iterate through each appliance
for appliance in df['appliance'].unique():
    appliance_data = df[df['appliance'] == appliance]
    on_time = None
    power_rating = None
    energy_consumed = 0  # In watt-hours

    for i, row in appliance_data.iterrows():
        if row['state'].lower() == 'on':
            on_time = row['timestamp']
            power_rating = row['power_consumption']  # Store power when turned ON

        elif row['state'].lower() == 'off':
            if on_time is not None:  # Ensure there was a previous "on" state
                duration = (row['timestamp'] - on_time).total_seconds() / 3600  # Convert seconds to hours
                energy_consumed += power_rating * duration  # Energy in Wh

                # Track monthly energy consumption
                month_year = on_time.strftime('%Y-%m')
                if month_year not in monthly_energy:
                    monthly_energy[month_year] = {}
                if appliance not in monthly_energy[month_year]:
                    monthly_energy[month_year][appliance] = 0
                monthly_energy[month_year][appliance] += power_rating * duration

                # Track yearly energy consumption
                year = on_time.strftime('%Y')
                if year not in yearly_energy:
                    yearly_energy[year] = {}
                if appliance not in yearly_energy[year]:
                    yearly_energy[year][appliance] = 0
                yearly_energy[year][appliance] += power_rating * duration

            on_time = None  # Reset on_time

    total_energy[appliance] = round(energy_consumed, 2)  # Store total consumption in Wh

# Convert total energy consumption from Wh to kWh (1 kWh = 1000 Wh)
total_kWh = sum(total_energy.values()) / 1000

# Calculate the final bill amount
total_bill = round(total_kWh * unit_rate, 2)

# Function to run the energy consumption prediction script
def run_prediction_script():
    try:
        subprocess.run(["/usr/local/bin/python3", "energy_consumption_prediction.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running the prediction script: {e}")

# Create the main window
window = tk.Tk()
window.title("Power Consumption Report")
window.geometry("1470x810")

# Apply a colorful theme
style = ttk.Style()
style.theme_use("clam")  # Use the "clam" theme for better customization

# Configure the button style (maroon)
style.configure("Forecast.TButton", 
                foreground="white",  # Text color
                background="#800000", # Button background color (Maroon)
                font=("Arial", 18, "bold"), # Font style
                padding=10) # Padding inside the button

# Configure hover effect (darker maroon)
style.map("Forecast.TButton",
          background=[("active", "indigo")])

# Customize the Treeview (table) appearance
style.configure("Treeview",
                background="#FEF8DD",  # Light green background
                foreground="indigo",  # Dark green text
                rowheight=38,
                fieldbackground="#E8F5E9")  # Light green background for cells

style.map("Treeview",
          background=[("selected", "#4CAF50")],  # Green background for selected rows
          foreground=[("selected", "white")])  # White text for selected rows

# Customize the headings of the Treeview
style.configure("Treeview.Heading",
                background="#4CAF50",  # Green background for headings
                foreground="white",  # White text for headings
                font=("Helvetica", 16, "bold"))

# Customize the Notebook (tabs) appearance
style.configure("TNotebook",
                background="#C8E6C9",  # Light green background for tabs
                tabmargins=[5, 5, 5, 0])  # Add margins to tabs

style.configure("TNotebook.Tab",
                background="bisque",  # Light green background for inactive tabs
                foreground="black",  # Dark green text for tabs
                padding=[50, 7],  # Add padding to tabs
                font=("Helvetica", 16, "bold"))

style.map("TNotebook.Tab",
          background=[("selected", "#4CAF50")],  # Green background for active tabs
          foreground=[("selected", "white")])  # White text for active tabs

# Create a notebook (tabbed interface)
notebook = ttk.Notebook(window)
notebook.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

# Total Energy Tab
total_tab = ttk.Frame(notebook)
notebook.add(total_tab, text="Total Energy")

total_table = ttk.Treeview(total_tab, columns=("Appliance", "Energy (Wh)"), show="headings")
total_table.heading("Appliance", text="Appliance")
total_table.heading("Energy (Wh)", text="Energy (Wh)")
total_table.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

for appliance, energy in total_energy.items():
    total_table.insert("", tk.END, values=(appliance, f"{energy} Wh"))

total_label = ttk.Label(total_tab, text=f"Total Energy Consumption: {total_kWh:.2f} kWh\nElectricity Bill Amount: ₹{total_bill}",
                        font=("Helvetica", 16, "bold"), foreground="#2E7D32")
total_label.pack(padx=10, pady=10)

# Monthly Energy Tab
monthly_tab = ttk.Frame(notebook)
notebook.add(monthly_tab, text="Monthly Energy")

monthly_table = ttk.Treeview(monthly_tab, columns=("Month", "Light (kWh)", "Fan (kWh)", "TV (kWh)", "Fridge (kWh)", "Total (kWh)", "Bill (₹)"), show="headings")
monthly_table.heading("Month", text="Month")
monthly_table.heading("Light (kWh)", text="Light (kWh)")
monthly_table.heading("Fan (kWh)", text="Fan (kWh)")
monthly_table.heading("TV (kWh)", text="TV (kWh)")
monthly_table.heading("Fridge (kWh)", text="Fridge (kWh)")
monthly_table.heading("Total (kWh)", text="Total (kWh)")
monthly_table.heading("Bill (₹)", text="Bill (₹)")
monthly_table.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

for month, appliances in monthly_energy.items():
    monthly_kWh = sum(appliances.values()) / 1000
    monthly_bill = round(monthly_kWh * unit_rate, 2)
    monthly_table.insert("", tk.END, values=(
        month,
        f"{appliances.get('Light', 0) / 1000:.2f}",
        f"{appliances.get('Fan', 0) / 1000:.2f}",
        f"{appliances.get('TV', 0) / 1000:.2f}",
        f"{appliances.get('Fridge', 0) / 1000:.2f}",
        f"{monthly_kWh:.2f}",
        f"₹{monthly_bill}"
    ))

# Yearly Energy Tab
yearly_tab = ttk.Frame(notebook)
notebook.add(yearly_tab, text="Yearly Energy")

yearly_table = ttk.Treeview(yearly_tab, columns=("Year", "Light (kWh)", "Fan (kWh)", "TV (kWh)", "Fridge (kWh)", "Total (kWh)", "Bill (₹)"), show="headings")
yearly_table.heading("Year", text="Year")
yearly_table.heading("Light (kWh)", text="Light (kWh)")
yearly_table.heading("Fan (kWh)", text="Fan (kWh)")
yearly_table.heading("TV (kWh)", text="TV (kWh)")
yearly_table.heading("Fridge (kWh)", text="Fridge (kWh)")
yearly_table.heading("Total (kWh)", text="Total (kWh)")
yearly_table.heading("Bill (₹)", text="Bill (₹)")
yearly_table.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

for year, appliances in yearly_energy.items():
    yearly_kWh = sum(appliances.values()) / 1000
    yearly_bill = round(yearly_kWh * unit_rate, 2)
    yearly_table.insert("", tk.END, values=(
        year,
        f"{appliances.get('Light', 0) / 1000:.2f}",
        f"{appliances.get('Fan', 0) / 1000:.2f}",
        f"{appliances.get('TV', 0) / 1000:.2f}",
        f"{appliances.get('Fridge', 0) / 1000:.2f}",
        f"{yearly_kWh:.2f}",
        f"₹{yearly_bill}"
    ))

# Add a button to show future month consumption forecast
forecast_button = ttk.Button(window, text="Show Future Month Consumption Forecast", command=run_prediction_script,style="Forecast.TButton")
forecast_button.pack(pady=10)

# Run the GUI
window.mainloop()