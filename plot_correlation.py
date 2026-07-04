import pandas as pd
import glob
import os
import matplotlib.pyplot as plt
import seaborn as sns

print("Loading traffic data...")
traffic_df = pd.read_csv('multi_route_traffic (1).csv')
traffic_df['timestamp'] = pd.to_datetime(traffic_df['timestamp'], format='%d-%m-%Y %H:%M')

min_dt = traffic_df['timestamp'].min()
max_dt = traffic_df['timestamp'].max()
print(f"Traffic data timeframe: {min_dt} to {max_dt}")

print("Loading and filtering pollution data...")
pollution_files = glob.glob('Pollution data/*.csv')
pollution_dfs = []
for f in pollution_files:
    df = pd.read_csv(f)
    df['Timestamp'] = pd.to_datetime(df['Timestamp']).dt.tz_localize(None)
    # Filter to traffic timeframe
    df = df[(df['Timestamp'] >= min_dt) & (df['Timestamp'] <= max_dt)]
    pollution_dfs.append(df)

poll_df = pd.concat(pollution_dfs, ignore_index=True)

print(f"Filtered pollution data rows: {len(poll_df)}")
if len(poll_df) > 0:
    print(f"Filtered pollution timeframe: {poll_df['Timestamp'].min()} to {poll_df['Timestamp'].max()}")

# Standardize Station names to merge
# In traffic: 'Bapuji Nagar, Bengaluru - KSPCB'
# In pollution: 'Bapuji Nagar, Bengaluru - KSPCB' (from Station Name column)
traffic_df.rename(columns={'station': 'Station Name'}, inplace=True)

# Merge datasets
print("Merging datasets on Timestamp and Station Name...")
merged_df = pd.merge_asof(
    traffic_df.sort_values('timestamp'),
    poll_df.sort_values('Timestamp'),
    left_on='timestamp',
    right_on='Timestamp',
    by='Station Name',
    direction='nearest',
    tolerance=pd.Timedelta('30min') # Since traffic is roughly 15min and pollution is 15min
)

print(f"Merged dataset rows: {len(merged_df)}")
print(merged_df.head())

# Drop rows without matched pollution data
merged_df = merged_df.dropna(subset=['PM2.5 (µg/m³)'])

if len(merged_df) == 0:
    print("Warning: No matching records found after merging!")
else:
    # Correlation Plot
    plt.figure(figsize=(10, 6))

    # We will plot Congestion Ratio vs PM2.5, PM10, NOx
    pollutants = ['PM2.5 (µg/m³)', 'PM10 (µg/m³)', 'NOx (ppb)']

    # Drop rows with NaN for these specific columns
    plot_df = merged_df[['congestion_ratio'] + pollutants].dropna()

    # Calculate correlation matrix
    corr = plot_df.corr()
    print("Correlation matrix:")
    print(corr)

    # Generate scatter plots with regression lines
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    for i, p in enumerate(pollutants):
        sns.regplot(ax=axes[i], x='congestion_ratio', y=p, data=plot_df, scatter_kws={'alpha':0.3})
        axes[i].set_title(f'Congestion Ratio vs {p}')
        axes[i].set_xlabel('Congestion Ratio')
        axes[i].set_ylabel(p)

    plt.tight_layout()
    plt.savefig('congestion_vs_pollutants.png')
    print("Saved correlation graph to congestion_vs_pollutants.png")
