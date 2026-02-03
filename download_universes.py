#!/usr/bin/env python3
"""
Universe Downloader - Download and cache stock lists for offline use

This utility helps you download S&P 500 and NASDAQ stock lists when you have
internet access, so they can be used later even if live sources are blocked.

Usage:
    python download_universes.py
"""

import pandas as pd
import requests
from io import StringIO
import json
from datetime import datetime

def download_sp500():
    """Download S&P 500 list from multiple sources"""
    print("Downloading S&P 500 list...")
    
    sources = [
        {
            "name": "Wikipedia",
            "url": "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
            "type": "html"
        },
        {
            "name": "datahub.io",
            "url": "https://datahub.io/core/s-and-p-500-companies/r/constituents.csv",
            "type": "csv"
        }
    ]
    
    for source in sources:
        try:
            print(f"  Trying {source['name']}...")
            headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0.0.0 Safari/537.36"
            }
            
            if source['type'] == 'html':
                tables = pd.read_html(
                    source['url'],
                    storage_options={'User-Agent': headers['User-Agent']}
                )
                df = tables[0]
                symbols = df['Symbol'].str.replace('.', '-', regex=False).tolist()
            else:
                resp = requests.get(source['url'], headers=headers, timeout=15)
                resp.raise_for_status()
                df = pd.read_csv(StringIO(resp.text))
                symbols = df['Symbol'].str.replace('.', '-', regex=False).tolist()
            
            print(f"  ✓ Success! Downloaded {len(symbols)} symbols from {source['name']}")
            
            # Save to CSV
            pd.DataFrame({'symbol': symbols}).to_csv('sp500_cache.csv', index=False)
            
            # Save metadata
            metadata = {
                'source': source['name'],
                'count': len(symbols),
                'downloaded': datetime.now().isoformat(),
                'symbols': symbols[:10]  # First 10 for preview
            }
            with open('sp500_cache_info.json', 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"  ✓ Saved to sp500_cache.csv")
            return symbols
            
        except Exception as e:
            print(f"  ✗ Failed: {e}")
            continue
    
    print("  ✗ All sources failed")
    return None

def download_nasdaq():
    """Download NASDAQ list"""
    print("\nDownloading NASDAQ list...")
    
    urls = [
        "http://ftp.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
        "https://ftp.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
    ]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36"
    }
    
    for url in urls:
        try:
            print(f"  Trying {url}...")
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
            
            print(f"  ✓ Success! Downloaded {len(symbols)} symbols")
            
            # Save to CSV
            pd.DataFrame({'symbol': symbols}).to_csv('nasdaq_cache.csv', index=False)
            
            # Save metadata
            metadata = {
                'source': url,
                'count': len(symbols),
                'downloaded': datetime.now().isoformat(),
                'symbols': symbols[:10]  # First 10 for preview
            }
            with open('nasdaq_cache_info.json', 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"  ✓ Saved to nasdaq_cache.csv")
            return symbols
            
        except Exception as e:
            print(f"  ✗ Failed: {e}")
            continue
    
    print("  ✗ All sources failed")
    return None

def main():
    print("="*60)
    print("Stock Universe Downloader")
    print("="*60)
    print()
    
    # Download S&P 500
    sp500 = download_sp500()
    
    # Download NASDAQ
    nasdaq = download_nasdaq()
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    if sp500:
        print(f"✓ S&P 500: {len(sp500)} symbols saved to sp500_cache.csv")
    else:
        print("✗ S&P 500: Download failed")
    
    if nasdaq:
        print(f"✓ NASDAQ: {len(nasdaq)} symbols saved to nasdaq_cache.csv")
    else:
        print("✗ NASDAQ: Download failed")
    
    if sp500 or nasdaq:
        print("\nTo use these cached lists, update the scanner to read from")
        print("the CSV files instead of downloading live data.")
        print("\nCache files created:")
        print("  - sp500_cache.csv (S&P 500 symbols)")
        print("  - sp500_cache_info.json (metadata)")
        print("  - nasdaq_cache.csv (NASDAQ symbols)")
        print("  - nasdaq_cache_info.json (metadata)")
    else:
        print("\n⚠ Warning: All downloads failed. Check your internet connection.")
        print("The scanner will use embedded fallback lists.")
    
    print()

if __name__ == "__main__":
    main()
