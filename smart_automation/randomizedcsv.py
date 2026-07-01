import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

# Define appliances and their power consumption when on
appliances = {
    "Light": 20,
    "Fan": 60,
    "TV": 100,
    "Fridge": 150
}

# Define the date range
start_date = datetime(2023, 11, 1)
end_date = datetime(2025, 3, 15)

# Initialize an empty list to store the data
data = []

# Generate random data
current_date = start_date
while current_date <= end_date:
    # Generate random timestamps for each day
    for _ in range(random.randint(5, 20)):  # Random number of events per day
        # Randomly select an appliance
        appliance = random.choice(list(appliances.keys()))
        # Randomly set the state (on/off)
        state = random.choice(["on", "off"])
        # Set power consumption based on state
        power_consumption = appliances[appliance] if state == "on" else 0
        # Generate a random time within the day
        random_time = current_date + timedelta(
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
        )
        # Append the data to the list
        data.append([random_time, appliance, state, power_consumption])
    # Move to the next day
    current_date += timedelta(days=1)

# Create a DataFrame
df = pd.DataFrame(data, columns=["timestamp", "appliance", "state", "power_consumption"])

# Sort by timestamp
df = df.sort_values(by="timestamp")

# Save to CSV
df.to_csv("power_consumption_log.csv", index=False)

print("CSV file generated successfully!")