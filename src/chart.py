from typing import Optional
import os
import pandas as pd
import matplotlib.pyplot as plt


def plot_monthly_growth(df: pd.DataFrame, output_path: Optional[str] = None) -> str:
    """Plot monthly percentage growth per share.

    - Expects DataFrame indexed by month labels (YYYY-MM), columns are tickers.
    - If column 'MEAN' exists, it is plotted with a dashed, thicker line.
    - Saves the chart to output_path if provided, else to 'output/monthly_growth.png'.
    - Returns the path to the saved image.
    """
    if df.empty:
        raise ValueError("No data to plot.")

    # Determine output path
    if not output_path:
        output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "monthly_growth.png")

    plt.figure(figsize=(12, 6))

    # Add strong zero line
    plt.axhline(0, color='black', linewidth=1.5, alpha=0.6)

    columns = list(df.columns)
    mean_present = "MEAN" in columns

    # Plot tickers excluding MEAN first
    tickers = [c for c in columns if c != "MEAN"]
    
    # Collect label data for collision resolution
    label_data = []
    
    for col in tickers:
        line, = plt.plot(df.index, df[col], label=col)
        
        series = df[col].dropna()
        if not series.empty:
            last_x = series.index[-1]
            last_y = series.iloc[-1]
            label_data.append({
                "text": col,
                "x": last_x,
                "y": last_y,
                "color": line.get_color(),
                "fontsize": 9,
                "weight": "bold"
            })

    # Plot MEAN with special style
    if mean_present:
        plt.plot(df.index, df["MEAN"], label="MEAN", linestyle="--", linewidth=2.5, color="black")
        series = df["MEAN"].dropna()
        if not series.empty:
            label_data.append({
                "text": "MEAN",
                "x": series.index[-1],
                "y": series.iloc[-1],
                "color": "black",
                "fontsize": 10,
                "weight": "bold"
            })

    # Adjust Y positions to avoid overlap
    if label_data:
        # Sort by Y
        label_data.sort(key=lambda d: d["y"])
        
        # Iterative collision resolution
        positions = [d["y"] for d in label_data]
        
        # Calculate dynamic min_dist based on data range
        # If range is small (e.g. FIIs), use smaller distance
        all_values = df.values.flatten()
        all_values = all_values[~pd.isna(all_values)]
        if len(all_values) > 0:
            data_range = all_values.max() - all_values.min()
            # Use 5% of the data range, but clamp between 0.5 and 3.0
            min_dist = max(0.5, min(3.0, data_range * 0.05))
        else:
            min_dist = 1.0

        n = len(positions)
        
        if n > 1:
            for _ in range(100):  # Max iterations
                changed = False
                for i in range(n - 1):
                    dist = positions[i+1] - positions[i]
                    if dist < min_dist:
                        overlap = min_dist - dist
                        # Push apart
                        positions[i] -= overlap / 2
                        positions[i+1] += overlap / 2
                        changed = True
                if not changed:
                    break
        
        # Plot annotations
        # We need numeric x-coordinates for precise placement
        # Since index is categorical (strings), matplotlib maps them to 0..N-1
        x_map = {date: i for i, date in enumerate(df.index)}
        
        for i, d in enumerate(label_data):
            original_y = d["y"]
            adjusted_y = positions[i]
            x_idx = x_map.get(d["x"], len(df.index) - 1)
            
            plt.annotate(
                d["text"],
                xy=(x_idx, original_y),
                xytext=(x_idx + 0.3, adjusted_y),  # Shift right by 0.3 units
                textcoords='data',
                color=d["color"],
                fontsize=d["fontsize"],
                weight=d["weight"],
                va="center",
                arrowprops=dict(
                    arrowstyle="-",
                    color=d["color"],
                    alpha=0.5,
                    linewidth=0.8
                )
            )

        # Ensure Y-axis limits include the labels
        current_ylim = plt.ylim()
        min_y = min(current_ylim[0], min(positions) - min_dist)
        max_y = max(current_ylim[1], max(positions) + min_dist)
        plt.ylim(min_y, max_y)

    plt.title("Monthly Percentage Growth per Share (Last 12 Months)")
    plt.xlabel("Month")
    plt.ylabel("Growth (%)")
    plt.xticks(rotation=45)
    plt.grid(True, linestyle=":", alpha=0.4)
    
    # Extend x-axis to make room for labels
    plt.xlim(right=len(df.index) + 2)
    
    plt.tight_layout()

    plt.savefig(output_path, dpi=150)
    plt.close()
    return output_path
