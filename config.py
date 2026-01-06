"""
Configuration settings for Google Maps Review Scraper
"""

# Place IDs to scrape
PLACE_IDS = [
    "ChIJ36Th6b5rXz4RreXsU7AuR6s",
    "ChIJ7yjDwL5rXz4RSrPvpTPKAuA"
]

# Browser settings
HEADLESS = False  # Visible browser for maximum review extraction
SLOW_MO = 50  # Milliseconds to slow down Playwright operations

# Proxy settings (set to None to disable proxy)
# Format: "http://username:password@proxy_host:port" or "http://proxy_host:port"
PROXY = {
    "server": "http://your_proxy_host:port",  # Replace with your proxy server
    # "username": "your_username",  # Uncomment if proxy requires auth
    # "password": "your_password",  # Uncomment if proxy requires auth
}
# Set to None to disable proxy
# PROXY = None

# Viewport settings (common screen resolutions)
VIEWPORT = {
    "width": 1920,
    "height": 1080
}

# Delay settings (in seconds) - randomized for human-like behavior
MIN_DELAY = 2.0
MAX_DELAY = 5.0
SCROLL_DELAY_MIN = 1.0
SCROLL_DELAY_MAX = 3.0

# Scroll settings
SCROLL_AMOUNT_MIN = 300
SCROLL_AMOUNT_MAX = 600
MAX_SCROLL_ATTEMPTS = 500  # Increased to load ALL reviews

# Output settings
OUTPUT_DIR = "output"
OUTPUT_FILENAME = "google_reviews.csv"

# Google Maps URL
GOOGLE_MAPS_BASE_URL = "https://www.google.com/maps/place/?q=place_id:"
