import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import scrolledtext
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

# Function to calculate energy consumption
def calculate_energy_consumption(data):
    # Ensure correct datetime format and sort data by timestamp
    data['timestamp'] = pd.to_datetime(data['timestamp'])
    data = data.sort_values(by='timestamp')
    
    # Calculate the next timestamp to compute the duration
    data['next_timestamp'] = data['timestamp'].shift(-1)
    data['duration'] = (data['next_timestamp'] - data['timestamp']).dt.total_seconds() / 3600  # Convert to hours
    
    # Remove last row with NaN duration
    data = data.iloc[:-1]
    
    # Calculate energy consumption for each record
    data['energy_consumption'] = data['power_consumption'] * data['duration']
    
    # Filter out rows where the appliance is off
    data = data[data['state'] == 'on']
    
    # Aggregate energy consumption by day
    daily_energy = data.groupby(data['timestamp'].dt.date)['energy_consumption'].sum().reset_index()
    daily_energy.columns = ['date', 'total_energy_consumption']
    
    # Convert date column to datetime and set as index
    daily_energy['date'] = pd.to_datetime(daily_energy['date'])
    daily_energy.set_index('date', inplace=True)
    
    # Reindex to include all days between the first and last day, fill missing days with 0
    all_days = pd.date_range(start=daily_energy.index.min(), end=daily_energy.index.max(), freq='D')
    daily_energy = daily_energy.reindex(all_days, fill_value=0)
    daily_energy.index.name = 'date'
    
    return daily_energy

def create_lag_features(series, n_lags=7):
    """
    Convert a 1D time series into a 2D array of lag features and a target.
    """
    X, y = [], []
    for i in range(n_lags, len(series)):
        X.append(series[i - n_lags:i])
        y.append(series[i])
    return np.array(X), np.array(y)

def forecast_next_days(model, recent_values, forecast_horizon=30):
    """
    Iteratively forecast 'forecast_horizon' days using the trained model.
    """
    preds = []
    current_window = recent_values.copy()
    
    for _ in range(forecast_horizon):
        x_input = current_window.reshape(1, -1)
        pred = model.predict(x_input)[0]
        preds.append(pred)
        current_window = np.append(current_window[1:], [pred])
    
    return np.array(preds)

def forecast_and_display():
    # Load the CSV data
    file_path = 'power_consumption_log.csv'
    data = pd.read_csv(file_path)
    
    # Convert timestamp to datetime
    data['timestamp'] = pd.to_datetime(data['timestamp'])
    
    # Calculate daily energy consumption
    daily_energy_consumption = calculate_energy_consumption(data)
    
    # Convert daily consumption to a NumPy array
    consumption_values = daily_energy_consumption['total_energy_consumption'].values
    
    # Ensure there is enough data
    if len(consumption_values) < 14:
        output_text.insert(tk.END, "Not enough data to build a model.\n")
        return
    
    # Create lag features
    n_lags = 7
    X, y = create_lag_features(consumption_values, n_lags=n_lags)
    
    # Use a time-aware split (first 80% training, last 20% testing)
    split_index = int(len(X) * 0.8)
    X_train, X_test = X[:split_index], X[split_index:]
    y_train, y_test = y[:split_index], y[split_index:]
    
    # Train the RandomForestRegressor
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    
    # Evaluate model performance on the test set
    y_pred_test = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred_test)
    output_text.insert(tk.END, f"Test MAE: {mae:.2f} watt-hour\n")
    
    # Monthly forecasting: forecast remaining days of current month and next month
    current_date = datetime.now()
    current_month = current_date.month
    current_year = current_date.year
    
    # Determine next month and year
    if current_month == 12:
        next_month = 1
        next_year = current_year + 1
    else:
        next_month = current_month + 1
        next_year = current_year
    
    # Filter daily data for the current month
    current_month_data = daily_energy_consumption[
        (daily_energy_consumption.index.month == current_month) &
        (daily_energy_consumption.index.year == current_year)
    ]
    
    if current_month_data.empty:
        output_text.insert(tk.END, f"No data available for current month ({current_month}/{current_year}).\n")
        return
    
    # Calculate total days in the current month
    if current_month == 12:
        days_in_current_month = (datetime(current_year+1, 1, 1) - datetime(current_year, current_month, 1)).days
    else:
        days_in_current_month = (datetime(current_year, current_month+1, 1) - datetime(current_year, current_month, 1)).days

    # Determine days already passed in the current month
    days_passed = len(current_month_data)
    # Days left to forecast in the current month
    remaining_days_current_month = days_in_current_month - days_passed

    # Ensure we have at least n_lags days for prediction
    if len(consumption_values) < n_lags:
        output_text.insert(tk.END, "Not enough data to forecast.\n")
        return

    # The last n_lags known days from the series
    recent_days = consumption_values[-n_lags:]
    
    # Forecast remaining days of the current month using the model
    forecast_remaining = forecast_next_days(model, recent_days, forecast_horizon=remaining_days_current_month)
    total_units_current_month = forecast_remaining.sum() / 1000  # Convert watt-hour to kWh
    
    # Update the series by appending the forecast for current month
    updated_series = np.append(consumption_values, forecast_remaining)
    
    # Determine the number of days in the next month
    if next_month == 12:
        days_in_next_month = (datetime(next_year+1, 1, 1) - datetime(next_year, next_month, 1)).days
    else:
        days_in_next_month = (datetime(next_year, next_month+1, 1) - datetime(next_year, next_month, 1)).days
    
    # Use the updated series to forecast the entire next month
    new_recent_days = updated_series[-n_lags:]
    forecast_next = forecast_next_days(model, new_recent_days, forecast_horizon=days_in_next_month)
    total_units_next_month = forecast_next.sum() / 1000  # Convert to kWh

    output_text.insert(tk.END,
                       f"Total Units Consumed (Forecast) for {current_month}/{current_year}: "
                       f"{total_units_current_month:.2f} kWh\n", ('units'))
    output_text.insert(tk.END,
                       f"Total Units Consumed (Forecast) for {next_month}/{next_year}: "
                       f"{total_units_next_month:.2f} kWh\n", ('units'))
    
    # Calculate the cost (rupees per kWh)
    cost_per_unit = 7
    total_cost_current_month = total_units_current_month * cost_per_unit
    total_cost_next_month = total_units_next_month * cost_per_unit

    output_text.insert(tk.END,
                       f"Total Cost for {current_month}/{current_year}: ₹{total_cost_current_month:.2f}\n", ('cost'))
    output_text.insert(tk.END,
                       f"Total Cost for {next_month}/{next_year}: ₹{total_cost_next_month:.2f}\n", ('cost'))

# --- Tkinter UI Setup ---
root = tk.Tk()
root.title("Power Consumption Forecast (Random Forest)")
root.configure(bg='#e0f7fa')
root.geometry("1470x810")

output_text = scrolledtext.ScrolledText(root, width=200, height=50, wrap=tk.WORD, bg='#f0f8ff', font=('Courier', 10))
output_text.pack(padx=10, pady=100)

output_text.tag_configure('header', foreground='#00008b', font=('Helvetica', 18, 'bold'))
output_text.tag_configure('units', foreground='#006400', font=('Arial', 25))
output_text.tag_configure('cost', foreground='#8b0000', font=('Arial', 25))

forecast_button = tk.Button(root,
                            text="Run Forecast",
                            command=forecast_and_display,
                            bg='white',
                            fg='green',
                            font=('Arial', 33, 'bold'))
forecast_button.pack(pady=10)

exit_button = tk.Button(root,
                        text="Exit",
                        command=root.destroy,
                        bg='#ff6f61',
                        fg='red',
                        font=('Arial', 29, 'bold'))
exit_button.pack(pady=2)

root.mainloop()
