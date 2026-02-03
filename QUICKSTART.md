# Quick Start Guide

Get scanning in 3 minutes!

## Step 1: Install Dependencies (1 minute)

```bash
pip install -r requirements.txt
```

## Step 2: Run Your First Scan (2 minutes)

```bash
python 200wma_scanner.py
```

That's it! Results will be saved to `scans/200WMA_scan_both_YYYY-MM-DD.csv`

## Step 3: Set Up Daily Automation (Optional)

### Option A: Simple Python Scheduler

```bash
# Run at 4:30 PM every day
python scheduler.py --time "16:30"
```

Keep this terminal running, or run in background:

```bash
# Linux/Mac
nohup python scheduler.py --time "16:30" &

# Windows - create a .bat file and run as scheduled task
```

### Option B: Cron (Linux/Mac - Better)

```bash
chmod +x setup_cron.sh
./setup_cron.sh
```

Follow the prompts to set your preferred time.

## What You Get

Each scan creates a CSV with stocks below their 200-week moving average:

```
symbol,price,200WMA,pct_below_200WMA,bucket
INTC,19.45,35.82,45.71,20%+
PYPL,64.23,78.91,18.60,10–20%
```

## Common Commands

```bash
# Scan only S&P 500
python 200wma_scanner.py --index sp500

# Scan only NASDAQ
python 200wma_scanner.py --index nasdaq

# Faster scanning (more parallel workers)
python 200wma_scanner.py --workers 20

# Run at 9 AM daily
python scheduler.py --time "09:00"
```

## Troubleshooting

**"No qualifying stocks found"**
- Normal! Market conditions vary. Try again later.

**Slow scanning?**
- Reduce workers: `--workers 5`

**Dependencies missing?**
- Run: `pip install --upgrade -r requirements.txt`

## Next Steps

- Read the full [README.md](README.md) for advanced features
- Check `scanner.log` for detailed progress
- Review your scans in the `scans/` directory

---

**Pro Tip**: Run scans after market close (4:30 PM ET or later) for most accurate data!
