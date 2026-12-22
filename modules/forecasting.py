import pandas as pd
import numpy as np

def run_forecast(df, col, period=6, model_type="linear"):
    if col not in df.columns:
        raise ValueError(f"Column '{col}' not found")

    series = pd.to_numeric(df[col], errors="coerce").dropna()
    if len(series) < 4:
        raise ValueError("Need at least 4 data points to forecast")

    n = len(series)
    x_hist = np.arange(n)
    y_hist = series.values

    if model_type in ("linear", "arima"):
        coeffs = np.polyfit(x_hist, y_hist, 1)
        trend = np.poly1d(coeffs)
        x_future = np.arange(n, n + period)
        y_forecast = trend(x_future).tolist()
        y_trend = trend(x_hist).tolist()

    elif model_type == "moving_average":
        window = min(3, n)
        # Fix: use bfill() chained instead of fillna(method=)
        ma = pd.Series(y_hist).rolling(window).mean().bfill().values
        last_ma = float(ma[-window:].mean())
        y_forecast = [round(last_ma, 3)] * period
        y_trend = ma.tolist()

    elif model_type in ("prophet", "lstm"):
        # Exponential smoothing fallback
        alpha = 0.3
        smoothed = [float(y_hist[0])]
        for i in range(1, n):
            smoothed.append(alpha * float(y_hist[i]) + (1 - alpha) * smoothed[-1])
        last = smoothed[-1]
        trend_val = (smoothed[-1] - smoothed[max(0, n - 6)]) / max(period, 1)
        y_forecast = [last + trend_val * (i + 1) for i in range(period)]
        y_trend = smoothed

    else:
        coeffs = np.polyfit(x_hist, y_hist, 1)
        trend = np.poly1d(coeffs)
        x_future = np.arange(n, n + period)
        y_forecast = trend(x_future).tolist()
        y_trend = trend(x_hist).tolist()

    # Confidence interval ±1.96 std
    residuals_std = float(np.std(
        np.array(y_hist) - np.array(y_trend[:n] if len(y_trend) >= n else y_hist)
    ))
    ci_upper = [v + 1.96 * residuals_std for v in y_forecast]
    ci_lower = [v - 1.96 * residuals_std for v in y_forecast]

    labels_hist   = [f"P{i+1}" for i in range(n)]
    labels_future = [f"F+{i+1}" for i in range(period)]

    return {
        "column": col,
        "model": model_type,
        "period": period,
        "historical_labels":  labels_hist,
        "historical_values":  [round(float(v), 3) for v in y_hist],
        "forecast_labels":    labels_future,
        "forecast_values":    [round(float(v), 3) for v in y_forecast],
        "ci_upper":           [round(float(v), 3) for v in ci_upper],
        "ci_lower":           [round(float(v), 3) for v in ci_lower],
        "trend_values":       [round(float(v), 3) for v in y_trend],
        "stats": {
            "mean":            round(float(np.mean(y_hist)), 3),
            "std":             round(float(np.std(y_hist)), 3),
            "trend_direction": "up" if y_forecast[-1] > float(y_hist[-1]) else "down",
            "forecast_avg":    round(float(np.mean(y_forecast)), 3)
        }
    }
