#!/usr/bin/env python3

import pandas as pd
import yfinance as yf
from datetime import date, datetime
import requests
from io import StringIO
import os
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# --------------------------------
# Configuration
# --------------------------------

UNIVERSE_CACHE = "universe_fallback.csv"

# Output directory - saves to ~/Documents/HDTT Docs/Stock_Data
OUTPUT_DIR = os.path.expanduser("~/Documents/HDTT Docs/Stock_Data")

MAX_WORKERS = 10  # Parallel downloads
LOG_FILE = "scanner.log"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# --------------------------------
# Embedded fallback universes
# --------------------------------

EMBEDDED_SP500 = [
    # Mega cap tech
    "AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA",
    # Financials
    "BRK-B", "JPM", "BAC", "WFC", "GS", "MS", "C", "BLK", "SCHW", "AXP",
    # Healthcare
    "JNJ", "UNH", "LLY", "PFE", "ABBV", "MRK", "TMO", "ABT", "DHR", "CVS",
    # Consumer
    "WMT", "HD", "PG", "KO", "PEP", "COST", "MCD", "NKE", "SBUX", "TGT",
    # Energy
    "XOM", "CVX", "COP", "SLB", "EOG", "PSX", "VLO", "MPC",
    # Industrials
    "BA", "HON", "UPS", "CAT", "GE", "MMM", "LMT", "RTX", "DE",
    # Tech & Communications
    "ORCL", "CRM", "ADBE", "CSCO", "INTC", "AMD", "AVGO", "QCOM", "TXN",
    "NFLX", "CMCSA", "DIS", "VZ", "T",
    # Other sectors
    "V", "MA", "PYPL", "NEE", "DUK", "SO", "AEP",
    "UNP", "NSC", "CSX",
    "LOW", "TJX", "ROST",
    "BMY", "AMGN", "GILD", "BIIB",
    "IBM", "NOW", "INTU", "AMAT", "ADI", "MU",
    "FDX", "ELV", "CI", "SPG", "AMT", "EQIX"
]

EMBEDDED_NASDAQ = [
    # Mega cap
    "AAPL", "MSFT", "AMZN", "GOOGL", "GOOG", "META", "NVDA", "TSLA",
    # Tech hardware/software
    "AVGO", "ORCL", "ADBE", "CRM", "INTC", "AMD", "QCOM", "TXN", "AMAT",
    "ADI", "MU", "NXPI", "MRVL", "LRCX", "KLAC", "SNPS", "CDNS",
    # Consumer/Retail
    "COST", "SBUX", "BKNG", "MAR", "ABNB", "EBAY", "JD", "DASH",
    # Biotech/Healthcare
    "AMGN", "GILD", "VRTX", "REGN", "BIIB", "ILMN", "MRNA", "ALXN",
    # Internet/Media
    "NFLX", "CMCSA", "ATVI", "EA", "CHTR", "ROKU", "SPOT",
    # Software/Services
    "INTU", "ADP", "PAYX", "WDAY", "TEAM", "ZM", "DDOG", "SNOW",
    # Semiconductors
    "ASML", "TSM", "NVDA", "AVGO", "QCOM",
    # Payments
    "PYPL", "SQ", "MELI",
    # Other
    "ISRG", "FAST", "CTAS", "VRSK", "NDAQ", "EXC", "XEL"
]

# --------------------------------
# Universe fetching functions
# --------------------------------

def fetch_sp500_symbols():
    """Fetch S&P 500 symbols from multiple sources"""
    
    # Source 1: Wikipedia (primary)
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        tables = pd.read_html(url, storage_options={'User-Agent': headers['User-Agent']})
        df = tables[0]
        symbols = df['Symbol'].str.replace('.', '-', regex=False).tolist()
        logger.info(f"Fetched {len(symbols)} S&P 500 symbols from Wikipedia")
        return symbols
    except Exception as e:
        logger.warning(f"Failed to fetch S&P 500 from Wikipedia: {e}")
    
    # Source 2: datahub.io (alternative)
    try:
        url = "https://datahub.io/core/s-and-p-500-companies/r/constituents.csv"
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        df = pd.read_csv(StringIO(resp.text))
        symbols = df['Symbol'].str.replace('.', '-', regex=False).tolist()
        logger.info(f"Fetched {len(symbols)} S&P 500 symbols from datahub.io")
        return symbols
    except Exception as e:
        logger.warning(f"Failed to fetch S&P 500 from datahub.io: {e}")
    
    return None

def fetch_nasdaq_symbols():
    """Fetch NASDAQ symbols from official source"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36"
    }
    
    # Try HTTP instead of HTTPS (FTP site may block HTTPS)
    urls = [
        "http://ftp.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
        "https://ftp.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
    ]

    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            resp.raise_for_status()

            df = pd.read_csv(StringIO(resp.text), sep="|")
            df = df[(df["Test Issue"] == "N") & (df["ETF"] == "N")]

            symbols = (
                df["Symbol"]
                .dropna()
                .str.replace(".", "-", regex=False)
                .tolist()
            )
            
            logger.info(f"Fetched {len(symbols)} NASDAQ symbols from {url}")
            return symbols

        except Exception as e:
            logger.debug(f"Failed to fetch from {url}: {e}")
            continue
    
    logger.warning("Failed to fetch NASDAQ symbols from all sources")
    return None

def get_universe(index_name="both"):
    """
    Get stock universe based on index_name
    
    Args:
        index_name: "sp500", "nasdaq", or "both" (default)
    
    Returns:
        List of stock symbols
    """
    symbols = []
    
    if index_name in ["sp500", "both"]:
        # Check for cached file first
        if os.path.exists("sp500_cache.csv"):
            try:
                df = pd.read_csv("sp500_cache.csv")
                cached_symbols = df['symbol'].dropna().tolist()
                logger.info(f"Using cached S&P 500 list ({len(cached_symbols)} symbols)")
                symbols.extend(cached_symbols)
            except Exception as e:
                logger.warning(f"Failed to read cached S&P 500: {e}")
                # Fall through to live fetch
                sp500 = fetch_sp500_symbols()
                if sp500:
                    symbols.extend(sp500)
                else:
                    logger.warning("Using embedded S&P 500 fallback")
                    symbols.extend(EMBEDDED_SP500)
        else:
            sp500 = fetch_sp500_symbols()
            if sp500:
                symbols.extend(sp500)
            else:
                logger.warning("Using embedded S&P 500 fallback")
                symbols.extend(EMBEDDED_SP500)
    
    if index_name in ["nasdaq", "both"]:
        # Check for cached file first
        if os.path.exists("nasdaq_cache.csv"):
            try:
                df = pd.read_csv("nasdaq_cache.csv")
                cached_symbols = df['symbol'].dropna().tolist()
                logger.info(f"Using cached NASDAQ list ({len(cached_symbols)} symbols)")
                symbols.extend(cached_symbols)
            except Exception as e:
                logger.warning(f"Failed to read cached NASDAQ: {e}")
                # Fall through to live fetch
                nasdaq = fetch_nasdaq_symbols()
                if nasdaq:
                    symbols.extend(nasdaq)
                else:
                    logger.warning("Using embedded NASDAQ fallback")
                    symbols.extend(EMBEDDED_NASDAQ)
        else:
            nasdaq = fetch_nasdaq_symbols()
            if nasdaq:
                symbols.extend(nasdaq)
            else:
                logger.warning("Using embedded NASDAQ fallback")
                symbols.extend(EMBEDDED_NASDAQ)
    
    # Remove duplicates and sort
    symbols = sorted(set(symbols))
    logger.info(f"Total universe size: {len(symbols)} symbols")
    
    return symbols

# --------------------------------
# Bucketing
# --------------------------------

def bucket_pct(pct):
    """Categorize percentage below 200WMA"""
    if pct < 5:
        return "0–5%"
    elif pct < 10:
        return "5–10%"
    elif pct < 20:
        return "10–20%"
    else:
        return "20%+"

# --------------------------------
# 200WMA calculation
# --------------------------------

def check_200wma(symbol):
    """
    Check if symbol is at or below 200-week moving average
    
    Args:
        symbol: Stock ticker symbol
    
    Returns:
        Dict with stock info if below 200WMA, None otherwise
    """
    try:
        df = yf.download(
            symbol,
            period="5y",
            interval="1wk",
            auto_adjust=True,
            progress=False
        )

        if df.empty or len(df) < 200:
            return None

        # Calculate 200WMA
        df["200WMA"] = df["Close"].rolling(200).mean()
        
        latest = df.dropna().iloc[-1]

        # Safe extraction to handle MultiIndex or Series
        close_val = latest["Close"]
        wma_val = latest["200WMA"]

        if hasattr(close_val, "iloc"):
            close_val = close_val.iloc[0]
        if hasattr(wma_val, "iloc"):
            wma_val = wma_val.iloc[0]

        price = float(close_val)
        wma200 = float(wma_val)

        # Check if price is at or below 200WMA
        if price <= wma200:
            pct_below = ((wma200 - price) / wma200) * 100

            return {
                "symbol": symbol,
                "price": round(price, 2),
                "200WMA": round(wma200, 2),
                "pct_below_200WMA": round(pct_below, 2),
                "bucket": bucket_pct(pct_below)
            }

    except Exception as e:
        logger.debug(f"Error processing {symbol}: {e}")
        pass

    return None

# --------------------------------
# Parallel scanning
# --------------------------------

def scan_symbols(symbols, max_workers=MAX_WORKERS):
    """
    Scan symbols in parallel for 200WMA signals
    
    Args:
        symbols: List of stock symbols to scan
        max_workers: Number of parallel workers
    
    Returns:
        List of dicts with stock info
    """
    results = []
    total = len(symbols)
    
    logger.info(f"Scanning {total} symbols with {max_workers} workers...")
    
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_symbol = {
            executor.submit(check_200wma, sym): sym 
            for sym in symbols
        }
        
        # Process completed tasks
        completed = 0
        for future in as_completed(future_to_symbol):
            completed += 1
            
            if completed % 100 == 0:
                elapsed = time.time() - start_time
                rate = completed / elapsed
                eta = (total - completed) / rate if rate > 0 else 0
                logger.info(
                    f"Progress: {completed}/{total} "
                    f"({completed/total*100:.1f}%) - "
                    f"ETA: {eta:.0f}s"
                )
            
            result = future.result()
            if result:
                logger.info(
                    f"MATCH: {result['symbol']} (${result['price']}) is "
                    f"{result['pct_below_200WMA']}% below 200WMA"
                )
                results.append(result)
    
    elapsed = time.time() - start_time
    logger.info(f"Scan completed in {elapsed:.1f}s")
    logger.info(f"Found {len(results)} stocks below 200WMA")
    
    return results

# --------------------------------
# CSV export
# --------------------------------

def save_results_to_csv(results, index_name="both"):
    """
    Save results to CSV file
    
    Args:
        results: List of result dicts
        index_name: Name of index scanned (for filename)
    """
    # Create output directory if it doesn't exist
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    if not results:
        logger.warning("No qualifying stocks found.")
        return None
    
    df = (
        pd.DataFrame(results)
        .sort_values("pct_below_200WMA", ascending=False)
    )
    
    today_str = date.today().isoformat()
    filename = os.path.join(
        OUTPUT_DIR, 
        f"200WMA_scan_{index_name}_{today_str}.csv"
    )
    df.to_csv(filename, index=False)
    
    logger.info(f"Saved {len(results)} results to {filename}")
    
    # Print summary
    print("\n" + "="*60)
    print(f"SCAN SUMMARY - {today_str}")
    print("="*60)
    print(f"Total stocks scanned: {len(results)}")
    print(f"\nBreakdown by bucket:")
    print(df['bucket'].value_counts().to_string())
    print(f"\nTop 10 stocks furthest below 200WMA:")
    print(df.head(10)[['symbol', 'price', '200WMA', 'pct_below_200WMA']].to_string())
    print("="*60 + "\n")
    
    return filename

# --------------------------------
# Main function
# --------------------------------

def main(index_name="both", max_workers=MAX_WORKERS):
    """
    Main scanning function
    
    Args:
        index_name: Which index to scan ("sp500", "nasdaq", or "both")
        max_workers: Number of parallel workers
    """
    logger.info(f"Starting 200WMA scan for {index_name.upper()}")
    
    # Get symbols
    symbols = get_universe(index_name)
    
    # Scan symbols
    results = scan_symbols(symbols, max_workers)
    
    # Save results
    filename = save_results_to_csv(results, index_name)
    
    return results, filename

# --------------------------------
# Entry point
# --------------------------------

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Scan stocks for 200-week moving average signals"
    )
    parser.add_argument(
        "--index",
        choices=["sp500", "nasdaq", "both"],
        default="both",
        help="Which index to scan (default: both)"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=MAX_WORKERS,
        help=f"Number of parallel workers (default: {MAX_WORKERS})"
    )
    
    args = parser.parse_args()
    
    main(index_name=args.index, max_workers=args.workers)
