"""
Utility functions for Google Maps Review Scraper
"""

import random
import asyncio
import csv
import os
from datetime import datetime
from config import (
    MIN_DELAY, MAX_DELAY, 
    SCROLL_DELAY_MIN, SCROLL_DELAY_MAX,
    SCROLL_AMOUNT_MIN, SCROLL_AMOUNT_MAX,
    OUTPUT_DIR
)


async def random_delay(min_delay: float = None, max_delay: float = None) -> None:
    """
    Wait for a random amount of time to simulate human behavior.
    """
    min_d = min_delay if min_delay is not None else MIN_DELAY
    max_d = max_delay if max_delay is not None else MAX_DELAY
    delay = random.uniform(min_d, max_d)
    await asyncio.sleep(delay)


async def random_scroll_delay() -> None:
    """
    Wait for a random amount of time between scrolls.
    """
    delay = random.uniform(SCROLL_DELAY_MIN, SCROLL_DELAY_MAX)
    await asyncio.sleep(delay)


def get_random_scroll_amount() -> int:
    """
    Get a random scroll amount to simulate human scrolling.
    """
    return random.randint(SCROLL_AMOUNT_MIN, SCROLL_AMOUNT_MAX)


async def human_mouse_movement(page, element) -> None:
    """
    Simulate human-like mouse movement to an element before clicking.
    """
    try:
        box = await element.bounding_box()
        if box:
            # Move to a random point within the element
            x = box['x'] + random.uniform(5, box['width'] - 5)
            y = box['y'] + random.uniform(5, box['height'] - 5)
            
            # Add some randomness to the movement
            await page.mouse.move(x, y, steps=random.randint(5, 15))
            await asyncio.sleep(random.uniform(0.1, 0.3))
    except Exception:
        pass  # Silently handle if element is not visible


def ensure_output_dir() -> str:
    """
    Ensure the output directory exists.
    """
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    return OUTPUT_DIR


def save_to_csv(reviews: list, filename: str = None) -> str:
    """
    Save reviews to a CSV file.
    
    Args:
        reviews: List of review dictionaries
        filename: Optional custom filename
    
    Returns:
        Path to the saved file
    """
    ensure_output_dir()
    
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"google_reviews_{timestamp}.csv"
    
    filepath = os.path.join(OUTPUT_DIR, filename)
    
    # CSV headers matching user requirements
    headers = [
        "PlaceID",
        "LocationLat",
        "LocationLong", 
        "LocationName",
        "LocationReviewsCount",
        "LocationRatings",
        "UserName",
        "ReviewDate",
        "ReviewText",
        "ReviewRating"
    ]
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for review in reviews:
            writer.writerow(review)
    
    return filepath


def parse_rating_from_aria(aria_label: str) -> str:
    """
    Parse rating from aria-label like "5 stars" or "4 stars".
    """
    if not aria_label:
        return ""
    try:
        # Extract number from string like "5 stars" or "Rated 4.5 out of 5"
        import re
        match = re.search(r'(\d+(?:\.\d+)?)', aria_label)
        if match:
            return match.group(1)
    except Exception:
        pass
    return ""


def parse_review_count(text: str) -> str:
    """
    Parse review count from text like "1,234 reviews" or "(1234)".
    """
    if not text:
        return ""
    try:
        import re
        # Remove commas and extract number
        clean_text = text.replace(',', '').replace('.', '')
        match = re.search(r'(\d+)', clean_text)
        if match:
            return match.group(1)
    except Exception:
        pass
    return ""
