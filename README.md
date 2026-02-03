# 200-Week Moving Average Stock Scanner

Automated scanner that identifies stocks trading at or below their 200-week moving average from the S&P 500 and NASDAQ indices.

## Features

- ✅ **Scans both S&P 500 and NASDAQ** (or individually)
- ✅ **Parallel processing** for fast scanning (10x faster than sequential)
- ✅ **Automated daily scans** with scheduling
- ✅ **Dated CSV outputs** saved in organized directory
- ✅ **Detailed logging** with progress tracking
- ✅ **Fallback universes** if live data unavailable
- ✅ **Categorization by bucket** (0-5%, 5-10%, 10-20%, 20%+)

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Verify Installation

```bash
python 200wma_scanner.py --help
```

## Usage

### Manual Scans

**Scan both S&P 500 and NASDAQ (default):**
```bash
python 200wma_scanner.py
```

**Scan only S&P 500:**
```bash
python 200wma_scanner.py --index sp500
```

**Scan only NASDAQ:**
```bash
python 200wma_scanner.py --index nasdaq
```

**Adjust parallel workers (default: 10):**
```bash
python 200wma_scanner.py --workers 20
```

### Automated Daily Scans

#### Option 1: Python Scheduler (Simple)

**Run daily at 4:30 PM:**
```bash
python scheduler.py --time "16:30"
```

**Run immediately AND schedule daily:**
```bash
python scheduler.py --time "16:30" --run-now
```

**Custom settings:**
```bash
python scheduler.py --time "09:00" --index sp500 --workers 15
```

#### Option 2: Cron (Linux/Mac - Recommended)

Add to crontab (`crontab -e`):

```cron
# Run daily at 4:30 PM
30 16 * * * cd /path/to/scanner && python 200wma_scanner.py >> cron.log 2>&1

# Run weekdays at 9:00 AM
0 9 * * 1-5 cd /path/to/scanner && python 200wma_scanner.py --index both >> cron.log 2>&1
```

#### Option 3: Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., Daily at 4:30 PM)
4. Action: Start a program
   - Program: `python.exe`
   - Arguments: `C:\path\to\200wma_scanner.py`
   - Start in: `C:\path\to\`

## Output

### CSV Files

Results are saved in the `scans/` directory:

```
scans/
  ├── 200WMA_scan_both_2026-01-28.csv
  ├── 200WMA_scan_sp500_2026-01-28.csv
  └── 200WMA_scan_nasdaq_2026-01-28.csv
```

### CSV Columns

| Column | Description |
|--------|-------------|
| `symbol` | Stock ticker |
| `price` | Current price |
| `200WMA` | 200-week moving average |
| `pct_below_200WMA` | Percentage below 200WMA |
| `bucket` | Category (0-5%, 5-10%, 10-20%, 20%+) |

### Example Output

```csv
symbol,price,200WMA,pct_below_200WMA,bucket
INTC,19.45,35.82,45.71,20%+
PYPL,64.23,78.91,18.60,10–20%
BA,156.78,182.34,14.02,10–20%
```

### Console Summary

```
============================================================
SCAN SUMMARY - 2026-01-28
============================================================
Total stocks scanned: 47

Breakdown by bucket:
20%+      23
10–20%    15
5–10%      6
0–5%       3

Top 10 stocks furthest below 200WMA:
   symbol   price  200WMA  pct_below_200WMA
0    INTC   19.45   35.82             45.71
1    PYPL   64.23   78.91             18.60
2      BA  156.78  182.34             14.02
...
============================================================
```

## Logging

Two log files are created:

- **`scanner.log`** - Detailed scan logs with progress
- **`scheduler.log`** - Scheduling activity (if using scheduler)

## Performance

- **Sequential scanning**: ~30-60 minutes for 3000+ stocks
- **Parallel scanning (10 workers)**: ~3-6 minutes for 3000+ stocks
- Adjust `--workers` based on your internet speed and API limits

## Troubleshooting

### "No qualifying stocks found"

This is normal if no stocks are below 200WMA. Market conditions vary.

### Rate Limiting / Slow Performance

Reduce workers:
```bash
python 200wma_scanner.py --workers 5
```

### Missing Dependencies

```bash
pip install --upgrade -r requirements.txt
```

### Permission Errors (Windows)

Run command prompt as Administrator.

### Cron Not Running

Check cron service is running:
```bash
sudo systemctl status cron  # Linux
```

Add full paths in crontab:
```cron
30 16 * * * /usr/bin/python3 /full/path/to/200wma_scanner.py
```

## Advanced Usage

### Import as Module

```python
from 200wma_scanner import main, get_universe

# Run custom scan
results, filename = main(index_name="sp500", max_workers=20)

# Get stock universe
symbols = get_universe("both")
```

### Filter Results

```python
import pandas as pd

df = pd.read_csv("scans/200WMA_scan_both_2026-01-28.csv")

# Only 20%+ below
deep_value = df[df['bucket'] == '20%+']

# Price under $50
cheap = df[df['price'] < 50]

# Sort by price
sorted_df = df.sort_values('price')
```

## Data Sources

- **S&P 500**: Wikipedia (real-time list)
- **NASDAQ**: NASDAQ FTP (official source)
- **Price Data**: Yahoo Finance via yfinance
- **Fallback**: Embedded symbol lists if live sources fail

## Best Practices

1. **Run after market close** - 4:30 PM ET or later for accurate data
2. **Save historical scans** - Track trends over time
3. **Combine with other filters** - 200WMA is just one indicator
4. **Review logs periodically** - Check for errors or warnings

## File Structure

```
.
├── 200wma_scanner.py      # Main scanner script
├── scheduler.py           # Automation scheduler
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── scanner.log           # Scan logs (created on first run)
├── scheduler.log         # Scheduler logs (created on first run)
└── scans/                # Output directory (created automatically)
    └── 200WMA_scan_*.csv
```

## License

MIT License - Free to use and modify

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review log files for error details
3. Ensure all dependencies are installed

---

**Note**: This scanner is for informational purposes only. Not financial advice. Always do your own research before making investment decisions.
