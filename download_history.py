import os
import yfinance as yf

# Ensure the data folder exists
os.makedirs('data', exist_ok=True)

# Download 30 days of 5-minute bars for ES=F
df = yf.download(tickers='ES=F', period='30d', interval='5m')

# Flatten MultiIndex columns if present (standard in newer yfinance versions)
if hasattr(df.columns, 'levels'):
  df.columns = df.columns.get_level_values(0)

# Remove timezone offset so Backtrader parses timestamps cleanly
df.index = df.index.tz_localize(None)
df.index.name = 'Datetime'

# Save to CSV inside your data folder
output_path = os.path.join('data', 'ES_F_30d_5m.csv')
df.to_csv(output_path)

print(f'Successfully saved {len(df)} bars to {output_path}')
print(df.tail(3))
