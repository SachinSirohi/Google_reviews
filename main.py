"""
Google Maps Review Scraper - Main Entry Point

Usage:
    python main.py                          # Scrape Place IDs from config.py
    python main.py --no-proxy               # Disable proxy
    python main.py --place-id ChIJ...       # Scrape specific Place ID
"""

import asyncio
import argparse
import sys

from config import PLACE_IDS, OUTPUT_FILENAME
from stealth_browser import create_stealth_browser, close_browser
from maps_scraper import GoogleMapsScraper
from utils import save_to_csv


async def main(place_ids: list, use_proxy: bool = True) -> None:
    """
    Main function to scrape reviews for all provided Place IDs.
    
    Args:
        place_ids: List of Google Maps Place IDs to scrape
        use_proxy: Whether to use proxy (set False to disable)
    """
    print("\n" + "=" * 60)
    print("  Google Maps Review Scraper")
    print("  With Anti-Detection Measures")
    print("=" * 60)
    print(f"\nPlace IDs to scrape: {len(place_ids)}")
    print(f"Proxy enabled: {use_proxy}")
    print()
    
    all_reviews = []
    playwright = None
    browser = None
    
    try:
        # Create stealth browser
        print("[INFO] Initializing stealth browser...")
        playwright, browser, context, page = await create_stealth_browser(use_proxy=use_proxy)
        print("[INFO] Browser initialized successfully")
        
        # Create scraper instance
        scraper = GoogleMapsScraper(page)
        
        # Scrape each place
        for i, place_id in enumerate(place_ids, 1):
            print(f"\n[{i}/{len(place_ids)}] Processing: {place_id}")
            
            try:
                reviews = await scraper.scrape_place(place_id)
                all_reviews.extend(reviews)
                print(f"[SUCCESS] Extracted {len(reviews)} reviews from {place_id}")
            except Exception as e:
                print(f"[ERROR] Failed to scrape {place_id}: {e}")
                continue
            
            # Add delay between places
            if i < len(place_ids):
                print("[INFO] Waiting before next place...")
                await asyncio.sleep(5)
        
        # Save results
        if all_reviews:
            filepath = save_to_csv(all_reviews, OUTPUT_FILENAME)
            print(f"\n{'=' * 60}")
            print(f"[SUCCESS] Saved {len(all_reviews)} reviews to: {filepath}")
            print(f"{'=' * 60}")
        else:
            print("\n[WARN] No reviews were extracted")
            
    except Exception as e:
        print(f"\n[ERROR] An error occurred: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        if browser:
            print("\n[INFO] Closing browser...")
            await close_browser(playwright, browser)
            print("[INFO] Browser closed")


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Scrape Google Maps reviews with anti-detection measures"
    )
    parser.add_argument(
        "--no-proxy",
        action="store_true",
        help="Disable proxy usage"
    )
    parser.add_argument(
        "--place-id",
        type=str,
        nargs="+",
        help="Specific Place ID(s) to scrape (overrides config.py)"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output filename (default: google_reviews.csv)"
    )
    
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    
    # Determine Place IDs to scrape
    place_ids = args.place_id if args.place_id else PLACE_IDS
    
    # Check if Place IDs are provided
    if not place_ids:
        print("[ERROR] No Place IDs provided. Either add them to config.py or use --place-id argument")
        sys.exit(1)
    
    # Determine proxy usage
    use_proxy = not args.no_proxy
    
    # Run the scraper
    asyncio.run(main(place_ids, use_proxy))
