import os
import pandas as pd

from config import load_series, load_brapi_key, load_proxies
from data_fetcher import fetch_monthly_returns
from chart import plot_monthly_growth

ROOT = os.path.dirname(os.path.dirname(__file__))
OUTPUT_DIR = os.path.join(ROOT, "output")


def main() -> None:
    all_series = load_series()
    brapi_token = load_brapi_key()
    proxies = load_proxies()
    
    if proxies:
        print("Using HTTP proxies from config.")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for series_name, tickers in all_series.items():
        print(f"\n--- Processing Series: {series_name} ---")
        print(f"Loaded {len(tickers)} tickers: {', '.join(tickers)}")

        df = fetch_monthly_returns(
            tickers,
            brapi_token=brapi_token,
            proxies=proxies,
        )
        if df.empty:
            print(f"Warning: Failed to fetch monthly returns for series '{series_name}'. Skipping.")
            continue

        # Compute mean monthly growth across all shares
        df["MEAN"] = df.mean(axis=1, skipna=True)

        # Save dataset
        csv_path = os.path.join(OUTPUT_DIR, f"monthly_growth_{series_name}.csv")
        df.to_csv(csv_path, index=True)
        print(f"Saved dataset to {csv_path}")

        # Plot chart
        img_path = os.path.join(OUTPUT_DIR, f"monthly_growth_{series_name}.png")
        plot_monthly_growth(df, output_path=img_path)
        print(f"Saved chart to {img_path}")


if __name__ == "__main__":
    main()
