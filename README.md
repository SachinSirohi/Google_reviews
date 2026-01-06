# Google Maps Review Scraper

A Python-based scraper using Playwright to extract all reviews from Google Maps locations using Place IDs, with comprehensive anti-detection measures.

## Features

- **Stealth Mode**: Uses `playwright-stealth` with custom anti-detection scripts
- **User Agent Rotation**: Rotates realistic browser fingerprints
- **Optional Proxy Support**: Configurable proxy with easy enable/disable
- **Human-like Behavior**: Random delays, mouse movements, variable scrolling
- **Deduplication**: Prevents duplicate reviews in output
- **Retry Logic**: Automatic retries on navigation failures
- **CSV Export**: All required fields including location info and review details

## Installation

```bash
# Clone the repository
git clone https://github.com/SachinSirohi/Google_reviews.git
cd Google_reviews

# Install dependencies
pip3 install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

## Usage

### Basic Usage (without proxy)
```bash
python3 main.py --no-proxy
```

### With Proxy (configure in config.py first)
```bash
python3 main.py
```

### Custom Place IDs
```bash
python3 main.py --place-id YOUR_PLACE_ID --no-proxy
```

## Configuration

Edit `config.py` to customize:
- `PLACE_IDS`: List of Google Maps Place IDs to scrape
- `HEADLESS`: Set to `True` for invisible browser, `False` for visible
- `PROXY`: Configure your proxy server details
- `MAX_SCROLL_ATTEMPTS`: Number of scrolls to load all reviews

## Output

CSV file saved to `output/google_reviews.csv` with columns:
- PlaceID
- LocationLat
- LocationLong
- LocationName
- LocationReviewsCount
- LocationRatings
- UserName
- ReviewDate
- ReviewText
- ReviewRating

## Project Structure

```
├── config.py           # Configuration settings
├── main.py             # Entry point
├── maps_scraper.py     # Main scraper logic
├── stealth_browser.py  # Anti-detection browser setup
├── utils.py            # Utility functions
├── requirements.txt    # Dependencies
└── output/             # CSV output directory
```

## Anti-Detection Measures

1. `playwright-stealth` integration
2. Random User Agent rotation
3. Disabled `navigator.webdriver` flag
4. Chrome channel for better headless compatibility
5. Random delays between actions (2-5 seconds)
6. Human-like scrolling patterns
7. Mouse movement simulation

## ⚠️ Disclaimer

This tool is for educational purposes only. Web scraping Google Maps may violate Google's Terms of Service. Please ensure compliance with local laws and Google's ToS before use.

## License

MIT
