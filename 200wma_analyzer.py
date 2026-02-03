#!/usr/bin/env python3

"""
200WMA Scan Analyzer
Analyzes daily 200WMA scan results to track trends and changes over time
"""

import pandas as pd
import os
from datetime import datetime, timedelta
import glob
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Configuration
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 8)

class WMAAnalyzer:
    """Analyze 200WMA scan results across multiple days"""
    
    def __init__(self, data_dir=None):
        """
        Initialize analyzer
        
        Args:
            data_dir: Directory containing CSV files. If None, uses current directory
        """
        self.data_dir = data_dir or os.getcwd()
        self.scans = {}
        self.dates = []
        
    def load_scans(self, pattern="200WMA_scan_*.csv"):
        """
        Load all scan files matching pattern
        
        Args:
            pattern: Glob pattern for CSV files
        """
        files = sorted(glob.glob(os.path.join(self.data_dir, pattern)))
        
        if not files:
            raise FileNotFoundError(f"No files found matching {pattern} in {self.data_dir}")
        
        print(f"Found {len(files)} scan files")
        
        for file in files:
            # Extract date from filename
            basename = os.path.basename(file)
            # Format: 200WMA_scan_both_2026-02-03.csv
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
        print(f"\nDate range: {self.dates[0]} to {self.dates[-1]}")
        
    def get_summary_stats(self):
        """Get summary statistics across all scans"""
        if not self.scans:
            raise ValueError("No scans loaded. Call load_scans() first.")
        
        summary = []
        
        for date in self.dates:
            df = self.scans[date]
            
            stats = {
                'date': date,
                'total_stocks': len(df),
                'avg_pct_below': df['pct_below_200WMA'].mean(),
                'median_pct_below': df['pct_below_200WMA'].median(),
                'max_pct_below': df['pct_below_200WMA'].max(),
                'min_pct_below': df['pct_below_200WMA'].min(),
            }
            
            # Count by bucket
            bucket_counts = df['bucket'].value_counts()
            for bucket in ['0–5%', '5–10%', '10–20%', '20%+']:
                stats[f'bucket_{bucket}'] = bucket_counts.get(bucket, 0)
            
            summary.append(stats)
        
        return pd.DataFrame(summary)
    
    def track_stock_changes(self):
        """Track which stocks entered/exited the below-200WMA list"""
        if len(self.dates) < 2:
            print("Need at least 2 scans to track changes")
            return None
        
        changes = []
        
        for i in range(1, len(self.dates)):
            prev_date = self.dates[i-1]
            curr_date = self.dates[i]
            
            prev_stocks = set(self.scans[prev_date]['symbol'])
            curr_stocks = set(self.scans[curr_date]['symbol'])
            
            new_stocks = curr_stocks - prev_stocks
            removed_stocks = prev_stocks - curr_stocks
            
            changes.append({
                'date': curr_date,
                'prev_date': prev_date,
                'new_entries': len(new_stocks),
                'new_symbols': sorted(list(new_stocks)),
                'exits': len(removed_stocks),
                'exit_symbols': sorted(list(removed_stocks)),
                'net_change': len(new_stocks) - len(removed_stocks)
            })
        
        return pd.DataFrame(changes)
    
    def get_persistent_stocks(self, min_days=None):
        """
        Find stocks that appear in multiple scans
        
        Args:
            min_days: Minimum number of days stock must appear. If None, uses all days.
        
        Returns:
            DataFrame with stock symbols and appearance counts
        """
        if not self.scans:
            raise ValueError("No scans loaded.")
        
        min_days = min_days or len(self.dates)
        
        # Count appearances
        all_symbols = []
        for date in self.dates:
            all_symbols.extend(self.scans[date]['symbol'].tolist())
        
        symbol_counts = pd.Series(all_symbols).value_counts()
        persistent = symbol_counts[symbol_counts >= min_days]
        
        # Get details for persistent stocks
        details = []
        for symbol in persistent.index:
            appearances = []
            pct_changes = []
            
            for date in self.dates:
                df = self.scans[date]
                stock_data = df[df['symbol'] == symbol]
                
                if not stock_data.empty:
                    appearances.append(date)
                    pct_changes.append(stock_data.iloc[0]['pct_below_200WMA'])
            
            details.append({
                'symbol': symbol,
                'days_present': len(appearances),
                'first_seen': min(appearances),
                'last_seen': max(appearances),
                'avg_pct_below': sum(pct_changes) / len(pct_changes),
                'max_pct_below': max(pct_changes),
                'min_pct_below': min(pct_changes),
                'pct_trend': pct_changes[-1] - pct_changes[0] if len(pct_changes) > 1 else 0
            })
        
        return pd.DataFrame(details).sort_values('days_present', ascending=False)
    
    def get_stock_history(self, symbol):
        """Get full history for a specific stock"""
        history = []
        
        for date in self.dates:
            df = self.scans[date]
            stock_data = df[df['symbol'] == symbol]
            
            if not stock_data.empty:
                row = stock_data.iloc[0]
                history.append({
                    'date': date,
                    'price': row['price'],
                    '200WMA': row['200WMA'],
                    'pct_below_200WMA': row['pct_below_200WMA'],
                    'bucket': row['bucket']
                })
            else:
                history.append({
                    'date': date,
                    'price': None,
                    '200WMA': None,
                    'pct_below_200WMA': None,
                    'bucket': None
                })
        
        return pd.DataFrame(history)
    
    def plot_trends(self, save_path=None):
        """Create visualization of trends over time"""
        summary = self.get_summary_stats()
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 10))
        fig.suptitle('200WMA Scan Analysis - Trends Over Time', fontsize=16, fontweight='bold')
        
        # Plot 1: Total stocks below 200WMA
        ax1 = axes[0, 0]
        ax1.plot(summary['date'], summary['total_stocks'], marker='o', linewidth=2, markersize=8)
        ax1.set_title('Total Stocks Below 200WMA', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('Number of Stocks')
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Average % below 200WMA
        ax2 = axes[0, 1]
        ax2.plot(summary['date'], summary['avg_pct_below'], marker='s', 
                color='orange', linewidth=2, markersize=8)
        ax2.set_title('Average % Below 200WMA', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Date')
        ax2.set_ylabel('Percentage (%)')
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Distribution by bucket
        ax3 = axes[1, 0]
        bucket_cols = [col for col in summary.columns if col.startswith('bucket_')]
        bucket_data = summary[bucket_cols]
        bucket_data.columns = [col.replace('bucket_', '') for col in bucket_cols]
        
        x = range(len(summary))
        width = 0.2
        colors = ['#2ecc71', '#f39c12', '#e74c3c', '#8e44ad']
        
        for i, (bucket, color) in enumerate(zip(bucket_data.columns, colors)):
            offset = (i - 1.5) * width
            ax3.bar([xi + offset for xi in x], bucket_data[bucket], 
                   width, label=bucket, color=color, alpha=0.8)
        
        ax3.set_title('Distribution by Bucket', fontsize=12, fontweight='bold')
        ax3.set_xlabel('Date')
        ax3.set_ylabel('Number of Stocks')
        ax3.set_xticks(x)
        ax3.set_xticklabels([d.strftime('%m-%d') for d in summary['date']], rotation=45)
        ax3.legend()
        ax3.grid(True, alpha=0.3, axis='y')
        
        # Plot 4: Min/Max range
        ax4 = axes[1, 1]
        ax4.fill_between(summary['date'], summary['min_pct_below'], 
                         summary['max_pct_below'], alpha=0.3, color='skyblue')
        ax4.plot(summary['date'], summary['median_pct_below'], marker='o', 
                color='darkblue', linewidth=2, markersize=8, label='Median')
        ax4.set_title('Range of % Below 200WMA', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Date')
        ax4.set_ylabel('Percentage (%)')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Chart saved to {save_path}")
        
        return fig
    
    def generate_report(self, output_file=None):
        """Generate comprehensive text report"""
        if not self.scans:
            raise ValueError("No scans loaded.")
        
        lines = []
        lines.append("=" * 80)
        lines.append("200WMA SCAN ANALYSIS REPORT")
        lines.append("=" * 80)
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Date Range: {self.dates[0]} to {self.dates[-1]}")
        lines.append(f"Total Scans: {len(self.dates)}")
        lines.append("")
        
        # Summary statistics
        summary = self.get_summary_stats()
        lines.append("-" * 80)
        lines.append("SUMMARY STATISTICS")
        lines.append("-" * 80)
        lines.append(f"Latest scan ({self.dates[-1]}):")
        lines.append(f"  Total stocks below 200WMA: {summary.iloc[-1]['total_stocks']}")
        lines.append(f"  Average % below: {summary.iloc[-1]['avg_pct_below']:.2f}%")
        lines.append(f"  Median % below: {summary.iloc[-1]['median_pct_below']:.2f}%")
        lines.append(f"  Range: {summary.iloc[-1]['min_pct_below']:.2f}% to {summary.iloc[-1]['max_pct_below']:.2f}%")
        lines.append("")
        
        if len(self.dates) > 1:
            change = summary.iloc[-1]['total_stocks'] - summary.iloc[0]['total_stocks']
            lines.append(f"Change from first scan ({self.dates[0]}):")
            lines.append(f"  Net change: {change:+d} stocks")
            lines.append("")
        
        # Changes tracking
        if len(self.dates) >= 2:
            changes = self.track_stock_changes()
            lines.append("-" * 80)
            lines.append("RECENT CHANGES (Latest Scan)")
            lines.append("-" * 80)
            latest_change = changes.iloc[-1]
            lines.append(f"Date: {latest_change['date']} (vs {latest_change['prev_date']})")
            lines.append(f"New entries: {latest_change['new_entries']}")
            if latest_change['new_symbols']:
                lines.append(f"  Symbols: {', '.join(latest_change['new_symbols'][:10])}")
                if len(latest_change['new_symbols']) > 10:
                    lines.append(f"  ... and {len(latest_change['new_symbols']) - 10} more")
            lines.append(f"Exits: {latest_change['exits']}")
            if latest_change['exit_symbols']:
                lines.append(f"  Symbols: {', '.join(latest_change['exit_symbols'][:10])}")
                if len(latest_change['exit_symbols']) > 10:
                    lines.append(f"  ... and {len(latest_change['exit_symbols']) - 10} more")
            lines.append(f"Net change: {latest_change['net_change']:+d}")
            lines.append("")
        
        # Persistent stocks
        persistent = self.get_persistent_stocks(min_days=len(self.dates))
        if not persistent.empty:
            lines.append("-" * 80)
            lines.append(f"PERSISTENT STOCKS (Present in ALL {len(self.dates)} scans)")
            lines.append("-" * 80)
            lines.append(f"Total: {len(persistent)} stocks")
            lines.append("")
            lines.append("Top 20 by average % below 200WMA:")
            top_persistent = persistent.nlargest(20, 'avg_pct_below')
            lines.append(f"{'Symbol':<8} {'Days':<6} {'Avg %':<8} {'Max %':<8} {'Trend':<8}")
            lines.append("-" * 50)
            for _, row in top_persistent.iterrows():
                lines.append(
                    f"{row['symbol']:<8} {row['days_present']:<6} "
                    f"{row['avg_pct_below']:>6.2f}% {row['max_pct_below']:>6.2f}% "
                    f"{row['pct_trend']:>+6.2f}%"
                )
            lines.append("")
        
        # Most recent deep discounts
        latest_df = self.scans[self.dates[-1]]
        deep_discounts = latest_df.nlargest(20, 'pct_below_200WMA')
        lines.append("-" * 80)
        lines.append(f"TOP 20 DEEPEST DISCOUNTS (as of {self.dates[-1]})")
        lines.append("-" * 80)
        lines.append(f"{'Symbol':<8} {'Price':<10} {'200WMA':<10} {'% Below':<10} {'Bucket'}")
        lines.append("-" * 60)
        for _, row in deep_discounts.iterrows():
            lines.append(
                f"{row['symbol']:<8} ${row['price']:<9.2f} ${row['200WMA']:<9.2f} "
                f"{row['pct_below_200WMA']:>6.2f}% {row['bucket']}"
            )
        
        lines.append("")
        lines.append("=" * 80)
        
        report = "\n".join(lines)
        
        if output_file:
            with open(output_file, 'w') as f:
                f.write(report)
            print(f"Report saved to {output_file}")
        
        return report


def main():
    """Main execution function"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Analyze 200WMA scan results over time"
    )
    parser.add_argument(
        '--dir',
        default='.',
        help='Directory containing CSV files (default: current directory)'
    )
    parser.add_argument(
        '--pattern',
        default='200WMA_scan_*.csv',
        help='File pattern to match (default: 200WMA_scan_*.csv)'
    )
    parser.add_argument(
        '--report',
        help='Save text report to file'
    )
    parser.add_argument(
        '--chart',
        help='Save chart to file'
    )
    parser.add_argument(
        '--stock',
        help='Show history for specific stock symbol'
    )
    parser.add_argument(
        '--persistent',
        type=int,
        metavar='DAYS',
        help='Show stocks present for at least N days'
    )
    
    args = parser.parse_args()
    
    # Initialize analyzer
    analyzer = WMAAnalyzer(data_dir=args.dir)
    
    # Load scans
    print(f"Loading scans from {args.dir}...")
    analyzer.load_scans(pattern=args.pattern)
    print()
    
    # Generate report
    if args.report:
        print(f"Generating report...")
        analyzer.generate_report(output_file=args.report)
    else:
        print(analyzer.generate_report())
    
    # Generate chart
    if args.chart:
        print(f"\nGenerating chart...")
        analyzer.plot_trends(save_path=args.chart)
        plt.close()
    
    # Stock-specific analysis
    if args.stock:
        print(f"\n" + "=" * 80)
        print(f"HISTORY FOR {args.stock.upper()}")
        print("=" * 80)
        history = analyzer.get_stock_history(args.stock.upper())
        print(history.to_string(index=False))
    
    # Persistent stocks
    if args.persistent:
        print(f"\n" + "=" * 80)
        print(f"STOCKS PRESENT FOR AT LEAST {args.persistent} DAYS")
        print("=" * 80)
        persistent = analyzer.get_persistent_stocks(min_days=args.persistent)
        if not persistent.empty:
            print(f"Found {len(persistent)} stocks")
            print()
            print(persistent.to_string(index=False))
        else:
            print("No stocks found matching criteria")


if __name__ == "__main__":
    main()
