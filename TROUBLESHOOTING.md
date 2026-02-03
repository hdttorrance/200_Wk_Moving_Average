# Troubleshooting Guide

## Network Issues

### Problem: "Failed to fetch S&P 500 from Wikipedia: HTTP Error 403: Forbidden"

**Cause**: Your network or location may be blocking access to Wikipedia.

**Solutions**:

1. **Use cached lists** (Recommended):
   ```bash
   # Download lists when you have open internet access
   python download_universes.py
   
   # The scanner will automatically use cached files
   python 200wma_scanner.py
   ```

2. **Use VPN**: Connect to a VPN and try again

3. **Use embedded fallback**: The scanner will automatically use built-in lists (limited to ~100 stocks)

### Problem: "Connection to ftp.nasdaqtrader.com timed out"

**Cause**: NASDAQ FTP server may be blocking HTTPS or experiencing issues.

**Solutions**:

1. **Download and cache** (Best solution):
   ```bash
   python download_universes.py
   ```

2. **Scanner will retry with HTTP**: The updated scanner tries both HTTP and HTTPS

3. **Use fallback lists**: Scanner automatically falls back to embedded lists

## Data Quality Issues

### Problem: Duplicate results with identical prices

**Example**:
```
INTU ($28.41) is 14.54% below 200WMA
CMCSA ($28.41) is 14.54% below 200WMA
```

**Cause**: This happens when:
1. Two stocks actually have the same price (rare but possible)
2. yfinance MultiIndex issue causing data mixing
3. Data fetching error

**Solutions**:

1. **Verify manually**:
   ```python
   import yfinance as yf
   
   # Check each stock individually
   intu = yf.download("INTU", period="5y", interval="1wk")
   print(intu.tail())
   
   cmcsa = yf.download("CMCSA", period="5y", interval="1wk")
   print(cmcsa.tail())
   ```

2. **Run scan again**: Sometimes temporary yfinance API issues resolve themselves

3. **Reduce workers**: Lower parallelism can reduce data mixing issues
   ```bash
   python 200wma_scanner.py --workers 5
   ```

### Problem: "No qualifying stocks found"

**Cause**: No stocks are currently below their 200WMA (market is strong)

**This is normal!** The 200WMA is a long-term indicator. In bull markets, few stocks trade below it.

**Solutions**:
- Wait and run again during market corrections
- Lower the threshold in the code (e.g., check for stocks within 5% of 200WMA)
- Use different timeframes (50-day MA, etc.)

## Performance Issues

### Problem: Scan is very slow

**Solutions**:

1. **Increase workers** (if you have good internet):
   ```bash
   python 200wma_scanner.py --workers 20
   ```

2. **Decrease workers** (if getting rate limited):
   ```bash
   python 200wma_scanner.py --workers 5
   ```

3. **Test with small subset first**:
   Edit the scanner and uncomment the test slice:
   ```python
   # In scan_symbols() function
   symbols = symbols[:50]  # Test with first 50
   ```

### Problem: yfinance warnings or errors

**Common warning**:
```
FutureWarning: Treating datetime data as categorical
```

**Solution**: This is harmless and fixed in the latest version. Update yfinance:
```bash
pip install --upgrade yfinance
```

## Cache and File Issues

### Problem: "Permission denied" when saving files

**Windows Solution**:
- Run Command Prompt as Administrator
- Or change the OUTPUT_DIR to a user-writable location

**Linux/Mac Solution**:
```bash
chmod 755 .
mkdir -p scans
chmod 755 scans
```

### Problem: Old cache files

**Clear cache**:
```bash
rm sp500_cache.csv sp500_cache_info.json
rm nasdaq_cache.csv nasdaq_cache_info.json
rm universe_fallback.csv
```

Then re-download:
```bash
python download_universes.py
```

## Automation Issues

### Scheduler not running

**Problem**: `python scheduler.py` starts but doesn't run scans

**Check**:
1. Verify the time format is correct (24-hour HH:MM)
2. Wait until the scheduled time
3. Check scheduler.log for errors

**Test immediately**:
```bash
python scheduler.py --time "16:30" --run-now
```

### Cron not running

**Problem**: Cron job doesn't execute

**Solutions**:

1. **Check cron service**:
   ```bash
   sudo systemctl status cron  # Linux
   # or
   sudo service cron status
   ```

2. **Use full paths in crontab**:
   ```cron
   30 16 * * * cd /full/path/to/scanner && /usr/bin/python3 200wma_scanner.py
   ```

3. **Check cron logs**:
   ```bash
   grep CRON /var/log/syslog  # Ubuntu/Debian
   tail -f /var/log/cron       # RedHat/CentOS
   ```

4. **Redirect errors to file**:
   ```cron
   30 16 * * * cd /path/to/scanner && python3 200wma_scanner.py >> cron.log 2>&1
   ```

## Import/Module Errors

### Problem: "ModuleNotFoundError: No module named 'pandas'"

**Solution**: Install dependencies:
```bash
pip install -r requirements.txt
```

### Problem: "ModuleNotFoundError: No module named '200wma_scanner'"

**Cause**: scheduler.py can't import the main scanner

**Solutions**:

1. **Run from same directory**:
   ```bash
   cd /path/to/scanner
   python scheduler.py
   ```

2. **Use absolute import**: Edit scheduler.py and change:
   ```python
   # From:
   from 200wma_scanner import main as run_scan
   
   # To:
   import sys
   sys.path.append('/full/path/to/scanner')
   from 200wma_scanner import main as run_scan
   ```

## Getting Help

### Enable debug logging

Edit scanner and change:
```python
logging.basicConfig(
    level=logging.DEBUG,  # Changed from INFO
    ...
)
```

### Check log files
- `scanner.log` - Main scanner activity
- `scheduler.log` - Scheduling events
- `cron.log` - Cron job output (if configured)

### Manual verification

Test individual stocks:
```python
import yfinance as yf
import pandas as pd

# Download data
df = yf.download("AAPL", period="5y", interval="1wk", auto_adjust=True)

# Calculate 200WMA
df["200WMA"] = df["Close"].rolling(200).mean()

# Check latest
print(df.tail())
print(f"Current price: {df['Close'].iloc[-1]}")
print(f"200WMA: {df['200WMA'].iloc[-1]}")
```

## Common Solutions Summary

| Problem | Quick Fix |
|---------|-----------|
| 403 Forbidden | Run `python download_universes.py` |
| Timeout | Use cached files or wait and retry |
| Duplicate data | Reduce workers to 5 |
| No results | Normal in bull markets |
| Slow scan | Adjust `--workers` parameter |
| Permission denied | Run as admin or change OUTPUT_DIR |
| Cron not working | Use full paths in crontab |
| Missing modules | Run `pip install -r requirements.txt` |

## Still Having Issues?

1. Delete all cache and log files
2. Reinstall dependencies: `pip install --upgrade -r requirements.txt`
3. Run with debug logging enabled
4. Test with a small subset (50 stocks)
5. Check the log files for specific error messages
