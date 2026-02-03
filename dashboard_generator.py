#!/usr/bin/env python3

"""
200WMA Interactive Dashboard Generator
Creates a comprehensive HTML dashboard with interactive charts and visualizations
"""

import pandas as pd
import os
import glob
import json
from datetime import datetime

class DashboardGenerator:
    """Generate interactive HTML dashboard from 200WMA scan data"""
    
    def __init__(self, data_dir=None):
        self.data_dir = data_dir or os.getcwd()
        self.scans = {}
        self.dates = []
        
    def load_scans(self, pattern="200WMA_scan_*.csv"):
        """Load all scan files"""
        files = sorted(glob.glob(os.path.join(self.data_dir, pattern)))
        
        if not files:
            raise FileNotFoundError(f"No files found matching {pattern}")
        
        print(f"Loading {len(files)} scan files...")
        
        for file in files:
            basename = os.path.basename(file)
            try:
                date_str = basename.split('_')[-1].replace('.csv', '')
                scan_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                
                df = pd.read_csv(file)
                self.scans[scan_date] = df
                self.dates.append(scan_date)
                
                print(f"  Loaded {len(df)} stocks from {basename}")
                
            except Exception as e:
                print(f"  Warning: Could not process {basename}: {e}")
        
        self.dates = sorted(self.dates)
        return len(self.scans)
    
    def prepare_data(self):
        """Prepare all data for the dashboard"""
        
        # Summary statistics
        summary = []
        for date in self.dates:
            df = self.scans[date]
            stats = {
                'date': date.isoformat(),
                'total': len(df),
                'avg_pct': round(df['pct_below_200WMA'].mean(), 2),
                'median_pct': round(df['pct_below_200WMA'].median(), 2),
                'bucket_0_5': len(df[df['bucket'] == '0–5%']),
                'bucket_5_10': len(df[df['bucket'] == '5–10%']),
                'bucket_10_20': len(df[df['bucket'] == '10–20%']),
                'bucket_20_plus': len(df[df['bucket'] == '20%+'])
            }
            summary.append(stats)
        
        # Track changes
        changes = []
        for i in range(1, len(self.dates)):
            prev_stocks = set(self.scans[self.dates[i-1]]['symbol'])
            curr_stocks = set(self.scans[self.dates[i]]['symbol'])
            
            new_stocks = curr_stocks - prev_stocks
            removed_stocks = prev_stocks - curr_stocks
            
            changes.append({
                'date': self.dates[i].isoformat(),
                'new': len(new_stocks),
                'removed': len(removed_stocks),
                'new_symbols': sorted(list(new_stocks)),
                'removed_symbols': sorted(list(removed_stocks))
            })
        
        # All stocks with history
        all_symbols = set()
        for df in self.scans.values():
            all_symbols.update(df['symbol'].tolist())
        
        stock_histories = {}
        for symbol in all_symbols:
            history = []
            for date in self.dates:
                df = self.scans[date]
                stock_data = df[df['symbol'] == symbol]
                
                if not stock_data.empty:
                    row = stock_data.iloc[0]
                    history.append({
                        'date': date.isoformat(),
                        'price': float(row['price']),
                        'wma': float(row['200WMA']),
                        'pct': float(row['pct_below_200WMA']),
                        'bucket': row['bucket']
                    })
            
            if history:
                stock_histories[symbol] = history
        
        # Latest stocks (full list)
        latest_date = self.dates[-1]
        latest_stocks = self.scans[latest_date].to_dict('records')
        
        # Clean up the data
        for stock in latest_stocks:
            stock['price'] = float(stock['price'])
            stock['200WMA'] = float(stock['200WMA'])
            stock['pct_below_200WMA'] = float(stock['pct_below_200WMA'])
        
        return {
            'summary': summary,
            'changes': changes,
            'stock_histories': stock_histories,
            'latest_stocks': latest_stocks,
            'date_range': {
                'start': self.dates[0].isoformat(),
                'end': self.dates[-1].isoformat()
            }
        }
    
    def generate_html(self, output_file='dashboard.html'):
        """Generate the interactive HTML dashboard"""
        
        data = self.prepare_data()
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>200WMA Analysis Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Space+Mono:wght@400;700&family=Crimson+Pro:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        :root {{
            --bg-primary: #0a0e27;
            --bg-secondary: #141b3d;
            --bg-tertiary: #1e2749;
            --accent-green: #00ff88;
            --accent-red: #ff3366;
            --accent-blue: #00d4ff;
            --accent-purple: #b366ff;
            --text-primary: #e8edf5;
            --text-secondary: #8b95b0;
            --border: #2a3558;
        }}
        
        body {{
            font-family: 'JetBrains Mono', monospace;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
            overflow-x: hidden;
        }}
        
        .dashboard-header {{
            background: linear-gradient(135deg, #1e2749 0%, #0a0e27 100%);
            border-bottom: 2px solid var(--accent-green);
            padding: 2rem 3rem;
            position: sticky;
            top: 0;
            z-index: 100;
            box-shadow: 0 4px 20px rgba(0, 255, 136, 0.1);
        }}
        
        .header-content {{
            max-width: 1600px;
            margin: 0 auto;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        h1 {{
            font-family: 'Space Mono', monospace;
            font-size: 2rem;
            font-weight: 700;
            letter-spacing: -0.5px;
            background: linear-gradient(135deg, var(--accent-green) 0%, var(--accent-blue) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}
        
        .date-range {{
            font-size: 0.9rem;
            color: var(--text-secondary);
            text-align: right;
        }}
        
        .date-range strong {{
            color: var(--accent-green);
            font-weight: 700;
        }}
        
        .container {{
            max-width: 1600px;
            margin: 0 auto;
            padding: 2rem 3rem;
        }}
        
        .nav-tabs {{
            display: flex;
            gap: 0.5rem;
            margin-bottom: 2rem;
            border-bottom: 1px solid var(--border);
            overflow-x: auto;
        }}
        
        .nav-tab {{
            padding: 1rem 2rem;
            background: transparent;
            border: none;
            color: var(--text-secondary);
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.9rem;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.3s ease;
            border-bottom: 3px solid transparent;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        
        .nav-tab:hover {{
            color: var(--accent-green);
            background: rgba(0, 255, 136, 0.05);
        }}
        
        .nav-tab.active {{
            color: var(--accent-green);
            border-bottom-color: var(--accent-green);
            background: rgba(0, 255, 136, 0.1);
        }}
        
        .tab-content {{
            display: none;
            animation: fadeIn 0.4s ease;
        }}
        
        .tab-content.active {{
            display: block;
        }}
        
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(10px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }}
        
        .stat-card {{
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            position: relative;
            overflow: hidden;
            transition: all 0.3s ease;
        }}
        
        .stat-card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 8px 30px rgba(0, 255, 136, 0.15);
            border-color: var(--accent-green);
        }}
        
        .stat-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 4px;
            height: 100%;
            background: linear-gradient(180deg, var(--accent-green) 0%, var(--accent-blue) 100%);
        }}
        
        .stat-label {{
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            color: var(--text-secondary);
            margin-bottom: 0.5rem;
        }}
        
        .stat-value {{
            font-size: 2.5rem;
            font-weight: 700;
            color: var(--accent-green);
            font-family: 'Space Mono', monospace;
        }}
        
        .stat-subtext {{
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin-top: 0.5rem;
        }}
        
        .chart-container {{
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            position: relative;
        }}
        
        .chart-title {{
            font-size: 1.2rem;
            font-weight: 700;
            margin-bottom: 1.5rem;
            color: var(--text-primary);
            font-family: 'Space Mono', monospace;
        }}
        
        .chart-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 2rem;
            margin-bottom: 2rem;
        }}
        
        .stock-table {{
            width: 100%;
            border-collapse: collapse;
            background: var(--bg-secondary);
            border-radius: 12px;
            overflow: hidden;
        }}
        
        .stock-table thead {{
            background: var(--bg-tertiary);
            position: sticky;
            top: 60px;
            z-index: 10;
        }}
        
        .stock-table th {{
            padding: 1rem;
            text-align: left;
            font-weight: 700;
            text-transform: uppercase;
            font-size: 0.75rem;
            letter-spacing: 1px;
            color: var(--accent-green);
            cursor: pointer;
            user-select: none;
        }}
        
        .stock-table th:hover {{
            background: rgba(0, 255, 136, 0.1);
        }}
        
        .stock-table td {{
            padding: 1rem;
            border-top: 1px solid var(--border);
        }}
        
        .stock-table tbody tr {{
            transition: all 0.2s ease;
        }}
        
        .stock-table tbody tr:hover {{
            background: rgba(0, 255, 136, 0.05);
            cursor: pointer;
        }}
        
        .symbol {{
            font-weight: 700;
            color: var(--accent-blue);
            font-family: 'Space Mono', monospace;
            font-size: 1rem;
        }}
        
        .price {{
            font-family: 'Space Mono', monospace;
            color: var(--text-primary);
        }}
        
        .pct-badge {{
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 700;
            font-family: 'Space Mono', monospace;
        }}
        
        .bucket-0-5 {{
            background: rgba(0, 255, 136, 0.2);
            color: var(--accent-green);
        }}
        
        .bucket-5-10 {{
            background: rgba(0, 212, 255, 0.2);
            color: var(--accent-blue);
        }}
        
        .bucket-10-20 {{
            background: rgba(179, 102, 255, 0.2);
            color: var(--accent-purple);
        }}
        
        .bucket-20-plus {{
            background: rgba(255, 51, 102, 0.2);
            color: var(--accent-red);
        }}
        
        .search-filter {{
            margin-bottom: 1.5rem;
            display: flex;
            gap: 1rem;
            flex-wrap: wrap;
        }}
        
        .search-input {{
            flex: 1;
            min-width: 300px;
            padding: 1rem 1.5rem;
            background: var(--bg-tertiary);
            border: 1px solid var(--border);
            border-radius: 8px;
            color: var(--text-primary);
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.9rem;
        }}
        
        .search-input:focus {{
            outline: none;
            border-color: var(--accent-green);
            box-shadow: 0 0 0 3px rgba(0, 255, 136, 0.1);
        }}
        
        .filter-btn {{
            padding: 1rem 1.5rem;
            background: var(--bg-tertiary);
            border: 1px solid var(--border);
            border-radius: 8px;
            color: var(--text-secondary);
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.85rem;
            cursor: pointer;
            transition: all 0.3s ease;
            text-transform: uppercase;
            letter-spacing: 1px;
            font-weight: 700;
        }}
        
        .filter-btn:hover,
        .filter-btn.active {{
            background: var(--accent-green);
            color: var(--bg-primary);
            border-color: var(--accent-green);
        }}
        
        .changes-list {{
            display: grid;
            gap: 1rem;
        }}
        
        .change-card {{
            background: var(--bg-secondary);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
        }}
        
        .change-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
            padding-bottom: 1rem;
            border-bottom: 1px solid var(--border);
        }}
        
        .change-date {{
            font-size: 1.1rem;
            font-weight: 700;
            color: var(--accent-green);
            font-family: 'Space Mono', monospace;
        }}
        
        .change-stats {{
            display: flex;
            gap: 2rem;
        }}
        
        .change-stat {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}
        
        .change-stat-value {{
            font-size: 1.5rem;
            font-weight: 700;
            font-family: 'Space Mono', monospace;
        }}
        
        .new-entry {{
            color: var(--accent-green);
        }}
        
        .exit {{
            color: var(--accent-red);
        }}
        
        .symbols-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(60px, 1fr));
            gap: 0.5rem;
        }}
        
        .symbol-chip {{
            padding: 0.5rem;
            background: var(--bg-tertiary);
            border-radius: 6px;
            text-align: center;
            font-size: 0.75rem;
            font-weight: 700;
            font-family: 'Space Mono', monospace;
            transition: all 0.2s ease;
        }}
        
        .symbol-chip:hover {{
            background: var(--accent-green);
            color: var(--bg-primary);
            transform: scale(1.05);
        }}
        
        .modal {{
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(10, 14, 39, 0.95);
            z-index: 1000;
            backdrop-filter: blur(10px);
        }}
        
        .modal.active {{
            display: flex;
            align-items: center;
            justify-content: center;
            animation: fadeIn 0.3s ease;
        }}
        
        .modal-content {{
            background: var(--bg-secondary);
            border: 2px solid var(--accent-green);
            border-radius: 16px;
            padding: 2rem;
            max-width: 900px;
            width: 90%;
            max-height: 90vh;
            overflow-y: auto;
            position: relative;
        }}
        
        .modal-close {{
            position: absolute;
            top: 1rem;
            right: 1rem;
            background: var(--accent-red);
            border: none;
            color: white;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            cursor: pointer;
            font-size: 1.5rem;
            font-weight: 700;
            transition: all 0.3s ease;
        }}
        
        .modal-close:hover {{
            transform: rotate(90deg);
            background: #ff6688;
        }}
        
        .loading {{
            text-align: center;
            padding: 3rem;
            color: var(--text-secondary);
        }}
        
        @media (max-width: 768px) {{
            .container {{
                padding: 1rem;
            }}
            
            .chart-grid {{
                grid-template-columns: 1fr;
            }}
            
            .stock-table {{
                font-size: 0.85rem;
            }}
            
            .stock-table th,
            .stock-table td {{
                padding: 0.75rem 0.5rem;
            }}
        }}
    </style>
</head>
<body>
    <div class="dashboard-header">
        <div class="header-content">
            <h1>⟨ 200WMA ANALYSIS ⟩</h1>
            <div class="date-range">
                <div>Analysis Period</div>
                <strong>{data['date_range']['start']}</strong> → <strong>{data['date_range']['end']}</strong>
            </div>
        </div>
    </div>

    <div class="container">
        <div class="nav-tabs">
            <button class="nav-tab active" onclick="showTab('overview')">Overview</button>
            <button class="nav-tab" onclick="showTab('stocks')">All Stocks</button>
            <button class="nav-tab" onclick="showTab('changes')">Changes</button>
            <button class="nav-tab" onclick="showTab('analysis')">Deep Analysis</button>
        </div>

        <!-- Overview Tab -->
        <div id="overview" class="tab-content active">
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-label">Latest Count</div>
                    <div class="stat-value">{data['summary'][-1]['total']}</div>
                    <div class="stat-subtext">stocks below 200WMA</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Average Discount</div>
                    <div class="stat-value">{data['summary'][-1]['avg_pct']:.1f}%</div>
                    <div class="stat-subtext">mean % below 200WMA</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Median Discount</div>
                    <div class="stat-value">{data['summary'][-1]['median_pct']:.1f}%</div>
                    <div class="stat-subtext">middle value</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Deep Discounts</div>
                    <div class="stat-value">{data['summary'][-1]['bucket_20_plus']}</div>
                    <div class="stat-subtext">stocks 20%+ below</div>
                </div>
            </div>

            <div class="chart-grid">
                <div class="chart-container">
                    <div class="chart-title">Total Stocks Below 200WMA</div>
                    <canvas id="totalChart"></canvas>
                </div>
                <div class="chart-container">
                    <div class="chart-title">Average % Below 200WMA</div>
                    <canvas id="avgPctChart"></canvas>
                </div>
            </div>

            <div class="chart-container">
                <div class="chart-title">Distribution by Bucket</div>
                <canvas id="bucketChart"></canvas>
            </div>
        </div>

        <!-- All Stocks Tab -->
        <div id="stocks" class="tab-content">
            <div class="search-filter">
                <input type="text" id="stockSearch" class="search-input" placeholder="Search by symbol...">
                <button class="filter-btn" onclick="filterBucket('all')">All</button>
                <button class="filter-btn" onclick="filterBucket('0–5%')">0-5%</button>
                <button class="filter-btn" onclick="filterBucket('5–10%')">5-10%</button>
                <button class="filter-btn" onclick="filterBucket('10–20%')">10-20%</button>
                <button class="filter-btn" onclick="filterBucket('20%+')">20%+</button>
            </div>

            <div style="overflow-x: auto;">
                <table class="stock-table" id="stockTable">
                    <thead>
                        <tr>
                            <th onclick="sortTable(0)">Symbol ▼</th>
                            <th onclick="sortTable(1)">Price</th>
                            <th onclick="sortTable(2)">200WMA</th>
                            <th onclick="sortTable(3)">% Below</th>
                            <th onclick="sortTable(4)">Bucket</th>
                        </tr>
                    </thead>
                    <tbody id="stockTableBody">
                        <!-- Populated by JavaScript -->
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Changes Tab -->
        <div id="changes" class="tab-content">
            <div class="changes-list" id="changesList">
                <!-- Populated by JavaScript -->
            </div>
        </div>

        <!-- Analysis Tab -->
        <div id="analysis" class="tab-content">
            <div class="chart-container">
                <div class="chart-title">Persistent Stocks Heatmap</div>
                <div id="heatmap"></div>
            </div>
            
            <div class="chart-grid">
                <div class="chart-container">
                    <div class="chart-title">New Entries vs Exits</div>
                    <canvas id="flowChart"></canvas>
                </div>
                <div class="chart-container">
                    <div class="chart-title">Bucket Distribution (Latest)</div>
                    <canvas id="pieChart"></canvas>
                </div>
            </div>
        </div>
    </div>

    <!-- Stock Detail Modal -->
    <div id="stockModal" class="modal">
        <div class="modal-content">
            <button class="modal-close" onclick="closeModal()">×</button>
            <div id="modalContent"></div>
        </div>
    </div>

    <script>
        // Data from Python
        const dashboardData = {json.dumps(data)};
        
        // Chart.js default config
        Chart.defaults.color = '#8b95b0';
        Chart.defaults.borderColor = '#2a3558';
        Chart.defaults.font.family = "'JetBrains Mono', monospace";
        
        // Tab switching
        function showTab(tabName) {{
            document.querySelectorAll('.tab-content').forEach(tab => {{
                tab.classList.remove('active');
            }});
            document.querySelectorAll('.nav-tab').forEach(btn => {{
                btn.classList.remove('active');
            }});
            
            document.getElementById(tabName).classList.add('active');
            event.target.classList.add('active');
        }}
        
        // Initialize Overview Charts
        function initOverviewCharts() {{
            const dates = dashboardData.summary.map(s => s.date);
            const totals = dashboardData.summary.map(s => s.total);
            const avgPcts = dashboardData.summary.map(s => s.avg_pct);
            
            // Total stocks chart
            new Chart(document.getElementById('totalChart'), {{
                type: 'line',
                data: {{
                    labels: dates,
                    datasets: [{{
                        label: 'Total Stocks',
                        data: totals,
                        borderColor: '#00ff88',
                        backgroundColor: 'rgba(0, 255, 136, 0.1)',
                        borderWidth: 3,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 6,
                        pointHoverRadius: 8
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ display: false }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            grid: {{ color: '#2a3558' }}
                        }},
                        x: {{
                            grid: {{ color: '#2a3558' }}
                        }}
                    }}
                }}
            }});
            
            // Average % chart
            new Chart(document.getElementById('avgPctChart'), {{
                type: 'line',
                data: {{
                    labels: dates,
                    datasets: [{{
                        label: 'Average %',
                        data: avgPcts,
                        borderColor: '#00d4ff',
                        backgroundColor: 'rgba(0, 212, 255, 0.1)',
                        borderWidth: 3,
                        fill: true,
                        tension: 0.4,
                        pointRadius: 6,
                        pointHoverRadius: 8
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ display: false }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            grid: {{ color: '#2a3558' }}
                        }},
                        x: {{
                            grid: {{ color: '#2a3558' }}
                        }}
                    }}
                }}
            }});
            
            // Bucket distribution chart
            new Chart(document.getElementById('bucketChart'), {{
                type: 'bar',
                data: {{
                    labels: dates,
                    datasets: [
                        {{
                            label: '0-5%',
                            data: dashboardData.summary.map(s => s.bucket_0_5),
                            backgroundColor: 'rgba(0, 255, 136, 0.8)',
                            borderColor: '#00ff88',
                            borderWidth: 2
                        }},
                        {{
                            label: '5-10%',
                            data: dashboardData.summary.map(s => s.bucket_5_10),
                            backgroundColor: 'rgba(0, 212, 255, 0.8)',
                            borderColor: '#00d4ff',
                            borderWidth: 2
                        }},
                        {{
                            label: '10-20%',
                            data: dashboardData.summary.map(s => s.bucket_10_20),
                            backgroundColor: 'rgba(179, 102, 255, 0.8)',
                            borderColor: '#b366ff',
                            borderWidth: 2
                        }},
                        {{
                            label: '20%+',
                            data: dashboardData.summary.map(s => s.bucket_20_plus),
                            backgroundColor: 'rgba(255, 51, 102, 0.8)',
                            borderColor: '#ff3366',
                            borderWidth: 2
                        }}
                    ]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{
                            position: 'top',
                            labels: {{
                                color: '#e8edf5',
                                font: {{ size: 12, weight: 'bold' }},
                                padding: 15
                            }}
                        }}
                    }},
                    scales: {{
                        x: {{
                            stacked: true,
                            grid: {{ color: '#2a3558' }}
                        }},
                        y: {{
                            stacked: true,
                            beginAtZero: true,
                            grid: {{ color: '#2a3558' }}
                        }}
                    }}
                }}
            }});
        }}
        
        // Populate stock table
        function populateStockTable(filter = 'all') {{
            const tbody = document.getElementById('stockTableBody');
            tbody.innerHTML = '';
            
            let stocks = dashboardData.latest_stocks;
            
            if (filter !== 'all') {{
                stocks = stocks.filter(s => s.bucket === filter);
            }}
            
            stocks.forEach(stock => {{
                const row = tbody.insertRow();
                row.onclick = () => showStockDetail(stock.symbol);
                
                const bucketClass = stock.bucket.replace('–', '-').replace('%+', '-plus').replace('%', '');
                
                row.innerHTML = `
                    <td><span class="symbol">${{stock.symbol}}</span></td>
                    <td class="price">$${{stock.price.toFixed(2)}}</td>
                    <td class="price">$${{stock['200WMA'].toFixed(2)}}</td>
                    <td><span class="pct-badge bucket-${{bucketClass}}">${{stock.pct_below_200WMA.toFixed(2)}}%</span></td>
                    <td><span class="pct-badge bucket-${{bucketClass}}">${{stock.bucket}}</span></td>
                `;
            }});
        }}
        
        // Filter stocks by bucket
        let currentFilter = 'all';
        function filterBucket(bucket) {{
            currentFilter = bucket;
            populateStockTable(bucket);
            
            document.querySelectorAll('.filter-btn').forEach(btn => {{
                btn.classList.remove('active');
            }});
            event.target.classList.add('active');
        }}
        
        // Search stocks
        document.addEventListener('DOMContentLoaded', () => {{
            document.getElementById('stockSearch').addEventListener('input', (e) => {{
                const search = e.target.value.toUpperCase();
                const rows = document.querySelectorAll('#stockTableBody tr');
                
                rows.forEach(row => {{
                    const symbol = row.cells[0].textContent;
                    if (symbol.includes(search)) {{
                        row.style.display = '';
                    }} else {{
                        row.style.display = 'none';
                    }}
                }});
            }});
        }});
        
        // Sort table
        let sortOrder = [1, 1, 1, 1, 1];
        function sortTable(col) {{
            const table = document.getElementById('stockTable');
            const tbody = table.querySelector('tbody');
            const rows = Array.from(tbody.rows);
            
            sortOrder[col] *= -1;
            
            rows.sort((a, b) => {{
                let aVal = a.cells[col].textContent.trim();
                let bVal = b.cells[col].textContent.trim();
                
                // Remove $ and % for numeric comparisons
                aVal = aVal.replace(/[$%]/g, '');
                bVal = bVal.replace(/[$%]/g, '');
                
                if (!isNaN(aVal) && !isNaN(bVal)) {{
                    return sortOrder[col] * (parseFloat(aVal) - parseFloat(bVal));
                }}
                
                return sortOrder[col] * aVal.localeCompare(bVal);
            }});
            
            tbody.innerHTML = '';
            rows.forEach(row => tbody.appendChild(row));
        }}
        
        // Populate changes list
        function populateChangesList() {{
            const container = document.getElementById('changesList');
            container.innerHTML = '';
            
            dashboardData.changes.reverse().forEach(change => {{
                const card = document.createElement('div');
                card.className = 'change-card';
                
                const newSymbols = change.new_symbols.slice(0, 20);
                const removedSymbols = change.removed_symbols.slice(0, 20);
                
                card.innerHTML = `
                    <div class="change-header">
                        <div class="change-date">${{change.date}}</div>
                        <div class="change-stats">
                            <div class="change-stat">
                                <span class="change-stat-value new-entry">+${{change.new}}</span>
                                <span>New</span>
                            </div>
                            <div class="change-stat">
                                <span class="change-stat-value exit">-${{change.removed}}</span>
                                <span>Exits</span>
                            </div>
                        </div>
                    </div>
                    
                    ${{change.new > 0 ? `
                        <div style="margin-bottom: 1rem;">
                            <div style="color: var(--accent-green); font-weight: 700; margin-bottom: 0.5rem;">NEW ENTRIES:</div>
                            <div class="symbols-grid">
                                ${{newSymbols.map(s => `<div class="symbol-chip" style="color: var(--accent-green);">${{s}}</div>`).join('')}}
                                ${{change.new_symbols.length > 20 ? `<div class="symbol-chip" style="color: var(--text-secondary);">+${{change.new_symbols.length - 20}}</div>` : ''}}
                            </div>
                        </div>
                    ` : ''}}
                    
                    ${{change.removed > 0 ? `
                        <div>
                            <div style="color: var(--accent-red); font-weight: 700; margin-bottom: 0.5rem;">EXITS:</div>
                            <div class="symbols-grid">
                                ${{removedSymbols.map(s => `<div class="symbol-chip" style="color: var(--accent-red);">${{s}}</div>`).join('')}}
                                ${{change.removed_symbols.length > 20 ? `<div class="symbol-chip" style="color: var(--text-secondary);">+${{change.removed_symbols.length - 20}}</div>` : ''}}
                            </div>
                        </div>
                    ` : ''}}
                `;
                
                container.appendChild(card);
            }});
        }}
        
        // Show stock detail modal
        function showStockDetail(symbol) {{
            const history = dashboardData.stock_histories[symbol];
            if (!history) return;
            
            const modal = document.getElementById('stockModal');
            const content = document.getElementById('modalContent');
            
            const dates = history.map(h => h.date);
            const prices = history.map(h => h.price);
            const wmas = history.map(h => h.wma);
            const pcts = history.map(h => h.pct);
            
            content.innerHTML = `
                <h2 style="font-family: 'Space Mono', monospace; color: var(--accent-green); margin-bottom: 2rem;">
                    ${{symbol}} - Historical Analysis
                </h2>
                <canvas id="stockDetailChart" style="height: 400px;"></canvas>
            `;
            
            modal.classList.add('active');
            
            // Create chart after modal is visible
            setTimeout(() => {{
                new Chart(document.getElementById('stockDetailChart'), {{
                    type: 'line',
                    data: {{
                        labels: dates,
                        datasets: [
                            {{
                                label: 'Price',
                                data: prices,
                                borderColor: '#00ff88',
                                backgroundColor: 'rgba(0, 255, 136, 0.1)',
                                borderWidth: 3,
                                yAxisID: 'y',
                                tension: 0.4
                            }},
                            {{
                                label: '200WMA',
                                data: wmas,
                                borderColor: '#00d4ff',
                                backgroundColor: 'rgba(0, 212, 255, 0.1)',
                                borderWidth: 3,
                                yAxisID: 'y',
                                tension: 0.4
                            }},
                            {{
                                label: '% Below',
                                data: pcts,
                                borderColor: '#ff3366',
                                backgroundColor: 'rgba(255, 51, 102, 0.1)',
                                borderWidth: 3,
                                yAxisID: 'y1',
                                tension: 0.4
                            }}
                        ]
                    }},
                    options: {{
                        responsive: true,
                        maintainAspectRatio: false,
                        interaction: {{
                            mode: 'index',
                            intersect: false
                        }},
                        plugins: {{
                            legend: {{
                                position: 'top',
                                labels: {{
                                    color: '#e8edf5',
                                    font: {{ size: 14, weight: 'bold' }}
                                }}
                            }}
                        }},
                        scales: {{
                            y: {{
                                type: 'linear',
                                display: true,
                                position: 'left',
                                title: {{
                                    display: true,
                                    text: 'Price ($)',
                                    color: '#e8edf5'
                                }},
                                grid: {{ color: '#2a3558' }}
                            }},
                            y1: {{
                                type: 'linear',
                                display: true,
                                position: 'right',
                                title: {{
                                    display: true,
                                    text: '% Below 200WMA',
                                    color: '#e8edf5'
                                }},
                                grid: {{ drawOnChartArea: false }}
                            }},
                            x: {{
                                grid: {{ color: '#2a3558' }}
                            }}
                        }}
                    }}
                }});
            }}, 100);
        }}
        
        function closeModal() {{
            document.getElementById('stockModal').classList.remove('active');
        }}
        
        // Initialize analysis charts
        function initAnalysisCharts() {{
            // Flow chart
            new Chart(document.getElementById('flowChart'), {{
                type: 'bar',
                data: {{
                    labels: dashboardData.changes.map(c => c.date),
                    datasets: [
                        {{
                            label: 'New Entries',
                            data: dashboardData.changes.map(c => c.new),
                            backgroundColor: 'rgba(0, 255, 136, 0.8)',
                            borderColor: '#00ff88',
                            borderWidth: 2
                        }},
                        {{
                            label: 'Exits',
                            data: dashboardData.changes.map(c => -c.removed),
                            backgroundColor: 'rgba(255, 51, 102, 0.8)',
                            borderColor: '#ff3366',
                            borderWidth: 2
                        }}
                    ]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{
                            position: 'top',
                            labels: {{
                                color: '#e8edf5',
                                font: {{ size: 12, weight: 'bold' }}
                            }}
                        }}
                    }},
                    scales: {{
                        y: {{
                            grid: {{ color: '#2a3558' }}
                        }},
                        x: {{
                            grid: {{ color: '#2a3558' }}
                        }}
                    }}
                }}
            }});
            
            // Pie chart
            const latest = dashboardData.summary[dashboardData.summary.length - 1];
            new Chart(document.getElementById('pieChart'), {{
                type: 'doughnut',
                data: {{
                    labels: ['0-5%', '5-10%', '10-20%', '20%+'],
                    datasets: [{{
                        data: [
                            latest.bucket_0_5,
                            latest.bucket_5_10,
                            latest.bucket_10_20,
                            latest.bucket_20_plus
                        ],
                        backgroundColor: [
                            'rgba(0, 255, 136, 0.8)',
                            'rgba(0, 212, 255, 0.8)',
                            'rgba(179, 102, 255, 0.8)',
                            'rgba(255, 51, 102, 0.8)'
                        ],
                        borderColor: [
                            '#00ff88',
                            '#00d4ff',
                            '#b366ff',
                            '#ff3366'
                        ],
                        borderWidth: 3
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{
                            position: 'right',
                            labels: {{
                                color: '#e8edf5',
                                font: {{ size: 14, weight: 'bold' }},
                                padding: 20
                            }}
                        }}
                    }}
                }}
            }});
        }}
        
        // Initialize heatmap
        function initHeatmap() {{
            const container = document.getElementById('heatmap');
            
            // Find stocks that appear in multiple scans
            const stockFrequency = {{}};
            Object.keys(dashboardData.stock_histories).forEach(symbol => {{
                stockFrequency[symbol] = dashboardData.stock_histories[symbol].length;
            }});
            
            // Get top persistent stocks
            const persistent = Object.entries(stockFrequency)
                .filter(([_, count]) => count > 1)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 20);
            
            if (persistent.length === 0) {{
                container.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 2rem;">No stocks found in multiple scans yet.</p>';
                return;
            }}
            
            const dates = dashboardData.summary.map(s => s.date);
            
            let html = '<div style="overflow-x: auto;">';
            html += '<table style="width: 100%; border-collapse: collapse;">';
            html += '<thead><tr><th style="padding: 0.5rem; text-align: left; position: sticky; left: 0; background: var(--bg-tertiary); z-index: 10;">Symbol</th>';
            dates.forEach(date => {{
                html += `<th style="padding: 0.5rem; text-align: center; min-width: 80px;">${{date}}</th>`;
            }});
            html += '</tr></thead><tbody>';
            
            persistent.forEach(([symbol, _]) => {{
                html += `<tr><td style="padding: 0.5rem; font-weight: 700; position: sticky; left: 0; background: var(--bg-secondary); color: var(--accent-blue);">${{symbol}}</td>`;
                
                dates.forEach(date => {{
                    const history = dashboardData.stock_histories[symbol];
                    const dayData = history.find(h => h.date === date);
                    
                    if (dayData) {{
                        const pct = dayData.pct;
                        let color = '#00ff88';
                        if (pct >= 20) color = '#ff3366';
                        else if (pct >= 10) color = '#b366ff';
                        else if (pct >= 5) color = '#00d4ff';
                        
                        html += `<td style="padding: 0.5rem; text-align: center; background: ${{color}}22; border: 1px solid ${{color}}44;">${{pct.toFixed(1)}}%</td>`;
                    }} else {{
                        html += '<td style="padding: 0.5rem; text-align: center; background: var(--bg-tertiary); opacity: 0.3;">-</td>';
                    }}
                }});
                
                html += '</tr>';
            }});
            
            html += '</tbody></table></div>';
            container.innerHTML = html;
        }}
        
        // Initialize everything
        document.addEventListener('DOMContentLoaded', () => {{
            initOverviewCharts();
            populateStockTable();
            populateChangesList();
            initAnalysisCharts();
            initHeatmap();
        }});
        
        // Close modal on escape
        document.addEventListener('keydown', (e) => {{
            if (e.key === 'Escape') {{
                closeModal();
            }}
        }});
    </script>
</body>
</html>
"""
        
        with open(output_file, 'w') as f:
            f.write(html)
        
        print(f"\n✓ Dashboard generated: {output_file}")
        print(f"  Open in browser to view interactive dashboard")
        
        return output_file


def main():
    """Main execution"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Generate interactive HTML dashboard from 200WMA scans"
    )
    parser.add_argument(
        '--dir',
        default='.',
        help='Directory containing CSV files'
    )
    parser.add_argument(
        '--output',
        default='dashboard.html',
        help='Output HTML file'
    )
    parser.add_argument(
        '--pattern',
        default='200WMA_scan_*.csv',
        help='File pattern to match'
    )
    
    args = parser.parse_args()
    
    generator = DashboardGenerator(data_dir=args.dir)
    generator.load_scans(pattern=args.pattern)
    generator.generate_html(output_file=args.output)


if __name__ == "__main__":
    main()
