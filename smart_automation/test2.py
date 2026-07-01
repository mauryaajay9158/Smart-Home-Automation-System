import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import scrolledtext
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

# Optimized function to calculate energy consumption
def calculate_energy_consumption(data):
    data['timestamp'] = pd.to_datetime(data['timestamp'])
    data = data.sort_values(by='timestamp')

    data['next_timestamp'] = data['timestamp'].shift(-1)
    data['duration'] = (data['next_timestamp'] - data['timestamp']).dt.total_seconds() / 3600  # Convert to hours

    data = data.iloc[:-1]  # Remove NaN values
    data['energy_consumption'] = data['power_consumption'] * data['duration']
    data = data[data['state'] == 'on']  # Filter only active states

    # Aggregate energy by date
    daily_energy = data.groupby(data['timestamp'].dt.date)['energy_consumption'].sum()
    daily_energy.index = pd.to_datetime(daily_energy.index)  # Convert index to datetime

    return daily_energy

# Optimized function to create lag features using NumPy
def create_lag_features(series, n_lags=7):
    series = np.array(series)  # Convert to NumPy for efficiency
    X = np.lib.stride_tricks.sliding_window_view(series, n_lags)[:-1]
    y = series[n_lags:]
    return X, y

# Optimized forecasting function
def forecast_next_days(model, recent_values, forecast_horizon=30):
    preds = np.zeros(forecast_horizon)
    current_window = recent_values.copy()

    for i in range(forecast_horizon):
        preds[i] = model.predict(current_window.reshape(1, -1))[0]
        current_window = np.roll(current_window, -1)
        current_window[-1] = preds[i]

    return preds

# Function to load data, train model, and forecast
def forecast_and_display():
    file_path = 'power_consumption_log.csv'
    data = pd.read_csv(file_path)
    data['timestamp'] = pd.to_datetime(data['timestamp'])

    # Calculate daily energy consumption
    daily_energy_consumption = calculate_energy_consumption(data)
    consumption_values = daily_energy_consumption.values

    if len(consumption_values) < 14:
        output_text.insert(tk.END, "Not enough data to build a model.\n")
        return

    # Lag feature creation
    n_lags = 7
    X, y = create_lag_features(consumption_values, n_lags=n_lags)

    # Train-test split (time-aware)
    split_index = int(len(X) * 0.8)
    X_train, X_test, y_train, y_test = X[:split_index], X[split_index:], y[:split_index], y[split_index:]

    # Train RandomForest with parallel processing
    model = RandomForestRegressor(n_estimators=150, n_jobs=-1, random_state=42)
    model.fit(X_train, y_train)

    # Evaluate model performance
    y_pred_test = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred_test)
    output_text.insert(tk.END, f"Test MAE: {mae:.2f} watt-hour\n")

    # Forecasting for current and next month
    current_date = datetime.now()
    current_month, current_year = current_date.month, current_date.year
    next_month, next_year = (1, current_year + 1) if current_month == 12 else (current_month + 1, current_year)

    # Filter data for current month
    current_month_data = daily_energy_consumption[
        (daily_energy_consumption.index.month == current_month) &
        (daily_energy_consumption.index.year == current_year)
    ]

    if current_month_data.empty:
        output_text.insert(tk.END, f"No data available for {current_month}/{current_year}.\n")
        return

    days_in_current_month = (datetime(current_year, current_month + 1, 1) - datetime(current_year, current_month, 1)).days
    days_passed = len(current_month_data)
    remaining_days_current_month = days_in_current_month - days_passed

    # Forecast remaining days
    if len(consumption_values) < n_lags:
        output_text.insert(tk.END, "Not enough data to forecast.\n")
        return

    recent_days = consumption_values[-n_lags:]
    forecast_remaining = forecast_next_days(model, recent_days, remaining_days_current_month)

    actual_consumption_current = current_month_data.sum()
    total_units_current_month = (actual_consumption_current + forecast_remaining.sum()) / 1000  # Convert watt-hour to kWh

    updated_series = np.append(consumption_values, forecast_remaining)

    # Forecast next month
    days_in_next_month = (datetime(next_year, next_month + 1, 1) - datetime(next_year, next_month, 1)).days
    forecast_next = forecast_next_days(model, updated_series[-n_lags:], days_in_next_month)
    total_units_next_month = forecast_next.sum() / 1000  # Convert to kWh

    output_text.insert(tk.END, f"Forecast for {current_month}/{current_year}: {total_units_current_month:.2f} kWh\n", ('units'))
    output_text.insert(tk.END, f"Forecast for {next_month}/{next_year}: {total_units_next_month:.2f} kWh\n", ('units'))

    # Cost estimation
    cost_per_unit = 7
    total_cost_current_month = total_units_current_month * cost_per_unit
    total_cost_next_month = total_units_next_month * cost_per_unit

    output_text.insert(tk.END, f"Total Cost for {current_month}/{current_year}: ₹{total_cost_current_month:.2f}\n", ('cost'))
    output_text.insert(tk.END, f"Total Cost for {next_month}/{next_year}: ₹{total_cost_next_month:.2f}\n", ('cost'))

# --- Tkinter UI Setup ---
root = tk.Tk()
root.title("Power Consumption Forecast")
root.configure(bg='#e0f7fa')
root.geometry("1470x810")

output_text = scrolledtext.ScrolledText(root, width=200, height=50, wrap=tk.WORD, bg='#f0f8ff', font=('Courier', 10))
output_text.pack(padx=10, pady=100)

output_text.tag_configure('units', foreground='#006400', font=('Helvetica', 12, 'bold'))
output_text.tag_configure('cost', foreground='#ff4500', font=('Helvetica', 12, 'bold'))

forecast_and_display()
root.mainloop()
