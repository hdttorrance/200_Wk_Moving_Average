# 200WMA Interactive Dashboard - Quick Start Guide

## 🎨 What You Get

An interactive, visually stunning HTML dashboard with:

### 📊 **4 Main Views:**

1. **OVERVIEW** - Key metrics and trend charts
   - Live stats cards showing latest count, averages, deep discounts
   - Total stocks below 200WMA trend line
   - Average % below 200WMA trend
   - Stacked bar chart showing bucket distribution

2. **ALL STOCKS** - Searchable, sortable stock table
   - Real-time search by symbol
   - Filter by bucket (0-5%, 5-10%, 10-20%, 20%+)
   - Click any column header to sort
   - Click any row to see detailed history

3. **CHANGES** - Daily entry/exit tracking
   - New entries in green
   - Exits in red
   - See all symbols that changed each day
   - Net change calculations

4. **DEEP ANALYSIS** - Advanced visualizations
   - Persistent stocks heatmap (shows which stocks appear multiple days)
   - New entries vs exits flow chart
   - Pie chart of current bucket distribution

### ✨ **Interactive Features:**

- **Click any stock** in the table → Opens detailed modal with price history chart
- **Hover over charts** → See exact values
- **Search & filter** → Find stocks instantly
- **Sort columns** → Click any header
- **Smooth animations** → Modern, responsive design

## 🚀 Usage

### Generate Dashboard

```bash
python3 dashboard_generator.py --dir /path/to/csv/files --output dashboard.html
```

### Options

- `--dir` - Directory with CSV files (default: current directory)
- `--output` - Output HTML filename (default: dashboard.html)
- `--pattern` - File pattern to match (default: 200WMA_scan_*.csv)

### Example

```bash
python3 dashboard_generator.py \
    --dir ~/Documents/HDTT\ Docs/Stock_Data \
    --output wma_dashboard.html
```

Then open `wma_dashboard.html` in any web browser!

## 🎯 Daily Workflow

```bash
# 1. Run your scanner
python3 200wma_scanner.py --index both

# 2. Generate dashboard
python3 dashboard_generator.py \
    --dir ~/Documents/HDTT\ Docs/Stock_Data \
    --output dashboard_$(date +%Y-%m-%d).html

# 3. Open in browser
open dashboard_$(date +%Y-%m-%d).html
```

## 💡 Tips

1. **Bookmark it** - Keep the dashboard open in a browser tab
2. **Regenerate daily** - Run after each scan to see updated trends
3. **Share it** - The HTML file is standalone, email it or share via Dropbox
4. **Click everything** - The dashboard is fully interactive
5. **Use filters** - Focus on specific buckets to find opportunities

## 🎨 Design Features

- **Dark cyberpunk aesthetic** with neon green/blue accents
- **Monospace fonts** (JetBrains Mono, Space Mono) for data clarity
- **Smooth animations** on every interaction
- **Color-coded buckets** for instant visual recognition:
  - 🟢 0-5% = Green (close to 200WMA)
  - 🔵 5-10% = Blue
  - 🟣 10-20% = Purple
  - 🔴 20%+ = Red (deep discount)

## 📱 Responsive

Works on desktop, tablet, and mobile devices.

## 🔧 Technical

- **Pure HTML/CSS/JavaScript** - No server needed
- **Chart.js** - Beautiful, interactive charts
- **Self-contained** - Everything in one file
- **Fast** - Loads instantly, even with hundreds of stocks

## 🆘 Troubleshooting

**Dashboard is blank:**
- Make sure CSV files are in the correct format
- Check browser console for errors (F12)

**Charts not showing:**
- Ensure internet connection (Chart.js loads from CDN)
- Try refreshing the page

**Stock history modal empty:**
- Stock may only appear in one scan
- Need 2+ scans to show trends

## 📊 What the Data Means

- **0-5% below** = Very close to 200WMA, potential bounce
- **5-10% below** = Mild discount, watch for entry
- **10-20% below** = Moderate discount, value opportunity
- **20%+ below** = Deep discount, high risk/reward

## 🔄 Updates

The dashboard automatically shows all data from CSV files. Just:
1. Add new daily CSV files to your folder
2. Regenerate the dashboard
3. All history updates automatically

No configuration needed!
