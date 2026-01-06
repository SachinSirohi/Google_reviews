"""
Google Maps Review Scraper
Extracts all reviews from Google Maps locations using Place IDs
"""

import asyncio
import re
from typing import Optional
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from config import GOOGLE_MAPS_BASE_URL, MAX_SCROLL_ATTEMPTS
from utils import (
    random_delay, 
    random_scroll_delay, 
    get_random_scroll_amount,
    human_mouse_movement,
    parse_rating_from_aria,
    parse_review_count
)


class GoogleMapsScraper:
    """
    Scraper for extracting reviews from Google Maps.
    """
    
    def __init__(self, page: Page):
        self.page = page
        self.location_data = {}
    
    async def navigate_to_place(self, place_id: str, max_retries: int = 3) -> bool:
        """
        Navigate to a Google Maps place using its Place ID.
        
        Args:
            place_id: Google Maps Place ID
            max_retries: Maximum number of retry attempts
            
        Returns:
            True if navigation successful, False otherwise
        """
        url = f"{GOOGLE_MAPS_BASE_URL}{place_id}"
        print(f"[INFO] Navigating to place: {place_id}")
        print(f"[INFO] URL: {url}")
        
        for attempt in range(max_retries):
            try:
                await self.page.goto(url, wait_until="load", timeout=90000)
                await random_delay(3, 5)
                
                # Handle consent dialog if it appears
                await self._handle_consent_dialog()
                
                # Wait for page to fully load by waiting for specific elements
                try:
                    # Wait for the main role content or a business-related element
                    await self.page.wait_for_selector('[role="main"], h1.DUwDvf, div.fontHeadlineLarge', timeout=20000)
                except Exception:
                    pass
                
                await random_delay(2, 3)
                return True
                
            except PlaywrightTimeout:
                print(f"[WARN] Attempt {attempt + 1}/{max_retries} - Timeout, retrying...")
                if attempt < max_retries - 1:
                    await random_delay(3, 5)
                    continue
                print(f"[ERROR] Timeout while navigating to {place_id} after {max_retries} attempts")
                return False
            except Exception as e:
                print(f"[ERROR] Failed to navigate (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await random_delay(3, 5)
                    continue
                return False
        
        return False
    
    async def _handle_consent_dialog(self) -> None:
        """
        Handle Google's consent/cookie dialog if it appears.
        """
        try:
            # Look for accept button in consent dialog
            consent_selectors = [
                'button:has-text("Accept all")',
                'button:has-text("Accept")',
                'button:has-text("I agree")',
                'button:has-text("Agree")',
                '[aria-label="Accept all"]',
                '[aria-label="Accept"]',
            ]
            
            for selector in consent_selectors:
                try:
                    button = self.page.locator(selector).first
                    if await button.is_visible(timeout=2000):
                        await human_mouse_movement(self.page, button)
                        await button.click()
                        await random_delay(1, 2)
                        print("[INFO] Accepted consent dialog")
                        return
                except Exception:
                    continue
        except Exception:
            pass  # No consent dialog, continue
    
    async def extract_location_info(self, place_id: str) -> dict:
        """
        Extract location information from the current page.
        
        Returns:
            Dictionary with location info
        """
        location_info = {
            "place_id": place_id,
            "name": "",
            "lat": "",
            "long": "",
            "rating": "",
            "reviews_count": ""
        }
        
        try:
            # Wait for the main panel to load (not the ad overlay)
            await random_delay(2, 3)
            
            # Extract location name - use more specific selectors
            try:
                # The place name is usually in a specific h1 within the main content area
                name_selectors = [
                    'div[role="main"] h1',
                    'h1.DUwDvf',
                    'h1.fontHeadlineLarge',
                    '[data-attrid="title"] span',
                ]
                for selector in name_selectors:
                    try:
                        name_elements = self.page.locator(selector)
                        count = await name_elements.count()
                        for i in range(count):
                            name_el = name_elements.nth(i)
                            if await name_el.is_visible(timeout=1000):
                                text = await name_el.text_content() or ""
                                # Skip ad-related headings
                                if text and "Why this ad" not in text and "Before you continue" not in text and len(text) > 2:
                                    location_info["name"] = text.strip()
                                    break
                        if location_info["name"]:
                            break
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Extract rating
            try:
                rating_selectors = [
                    'div.F7nice span[aria-hidden="true"]',
                    'span.ceNzKf[role="img"]',
                    'div[role="img"][aria-label*="stars"]',
                    'span[class*="fontDisplayLarge"]',
                ]
                for selector in rating_selectors:
                    try:
                        rating_elements = self.page.locator(selector)
                        count = await rating_elements.count()
                        for i in range(count):
                            rating_el = rating_elements.nth(i)
                            if await rating_el.is_visible(timeout=1000):
                                # Try aria-label first
                                aria_label = await rating_el.get_attribute('aria-label')
                                if aria_label and 'star' in aria_label.lower():
                                    location_info["rating"] = parse_rating_from_aria(aria_label)
                                    break
                                # Try text content
                                text = await rating_el.text_content() or ""
                                if text and re.search(r'^\d+\.?\d*$', text.strip()):
                                    location_info["rating"] = text.strip()
                                    break
                        if location_info["rating"]:
                            break
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Extract reviews count
            try:
                reviews_selectors = [
                    'div.F7nice span:has-text("(")',
                    'button[jsaction*="reviews"]',
                    'span[aria-label*="reviews"]',
                    'button:has-text("reviews")',
                ]
                for selector in reviews_selectors:
                    try:
                        reviews_elements = self.page.locator(selector)
                        count = await reviews_elements.count()
                        for i in range(count):
                            reviews_el = reviews_elements.nth(i)
                            if await reviews_el.is_visible(timeout=1000):
                                text = await reviews_el.text_content() or ""
                                if text:
                                    count_str = parse_review_count(text)
                                    if count_str:
                                        location_info["reviews_count"] = count_str
                                        break
                        if location_info["reviews_count"]:
                            break
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Extract coordinates from URL
            try:
                # Wait a bit for URL to update with coordinates
                await random_delay(1, 2)
                current_url = self.page.url
                coord_match = re.search(r'@(-?\d+\.\d+),(-?\d+\.\d+)', current_url)
                if coord_match:
                    location_info["lat"] = coord_match.group(1)
                    location_info["long"] = coord_match.group(2)
            except Exception:
                pass
            
            self.location_data = location_info
            print(f"[INFO] Location: {location_info['name']}")
            print(f"[INFO] Rating: {location_info['rating']}, Reviews: {location_info['reviews_count']}")
            print(f"[INFO] Coordinates: {location_info['lat']}, {location_info['long']}")
            
        except Exception as e:
            print(f"[ERROR] Failed to extract location info: {e}")
        
        return location_info
    
    async def click_reviews_tab(self) -> bool:
        """
        Click on the Reviews tab to show all reviews.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            reviews_tab_selectors = [
                'button[aria-label*="Reviews"]',
                'button:has-text("Reviews")',
                '[role="tab"]:has-text("Reviews")',
                'button[data-tab-index="1"]',
            ]
            
            for selector in reviews_tab_selectors:
                try:
                    tab = self.page.locator(selector).first
                    if await tab.is_visible(timeout=3000):
                        await human_mouse_movement(self.page, tab)
                        await random_delay(0.5, 1)
                        await tab.click()
                        await random_delay(2, 3)
                        print("[INFO] Clicked Reviews tab")
                        return True
                except Exception:
                    continue
            
            print("[WARN] Could not find Reviews tab")
            return False
            
        except Exception as e:
            print(f"[ERROR] Failed to click reviews tab: {e}")
            return False
    
    async def scroll_to_load_all_reviews(self) -> None:
        """
        Scroll through the reviews panel to load all reviews.
        """
        print("[INFO] Scrolling to load all reviews...")
        
        # Find the scrollable reviews container
        scroll_selectors = [
            'div[role="main"] div[tabindex="-1"]',
            'div.m6QErb.DxyBCb.kA9KIf.dS8AEf',
            'div[class*="m6QErb"]',
        ]
        
        scrollable = None
        for selector in scroll_selectors:
            try:
                element = self.page.locator(selector).first
                if await element.is_visible(timeout=3000):
                    scrollable = element
                    break
            except Exception:
                continue
        
        if not scrollable:
            print("[WARN] Could not find scrollable container")
            return
        
        last_review_count = 0
        no_change_count = 0
        
        for i in range(MAX_SCROLL_ATTEMPTS):
            # Count current reviews
            try:
                reviews = self.page.locator('[data-review-id], div[class*="jftiEf"]')
                current_count = await reviews.count()
                
                if current_count == last_review_count:
                    no_change_count += 1
                    # Increased threshold - wait for 10 scrolls with no new reviews before stopping
                    if no_change_count >= 10:
                        print(f"[INFO] Finished loading. Total reviews found: {current_count}")
                        break
                else:
                    no_change_count = 0
                    last_review_count = current_count
                
                if i % 20 == 0:
                    print(f"[INFO] Loaded {current_count} reviews so far... (scroll {i})")
                
            except Exception:
                pass
            
            # Perform scroll
            scroll_amount = get_random_scroll_amount()
            try:
                await scrollable.evaluate(f"el => el.scrollTop += {scroll_amount}")
            except Exception:
                try:
                    await self.page.mouse.wheel(0, scroll_amount)
                except Exception:
                    pass
            
            await random_scroll_delay()
    
    async def expand_review_texts(self) -> None:
        """
        Click all 'More' buttons to expand truncated review texts.
        """
        try:
            more_buttons = self.page.locator('button:has-text("More"), button[aria-label*="more"], span:has-text("More")')
            count = await more_buttons.count()
            
            for i in range(min(count, 100)):  # Limit to prevent infinite loops
                try:
                    button = more_buttons.nth(i)
                    if await button.is_visible():
                        await button.click()
                        await asyncio.sleep(0.2)
                except Exception:
                    continue
                    
            if count > 0:
                print(f"[INFO] Expanded {min(count, 100)} review texts")
                
        except Exception:
            pass
    
    async def extract_reviews(self, place_id: str) -> list:
        """
        Extract all reviews from the current page.
        
        Args:
            place_id: The Place ID for this location
            
        Returns:
            List of review dictionaries
        """
        reviews = []
        
        try:
            # Wait a bit for reviews to stabilize
            await random_delay(1, 2)
            
            # Find all review containers
            review_selectors = [
                'div[data-review-id]',
                'div[class*="jftiEf fontBodyMedium"]',
                'div[class*="jftiEf"]',
            ]
            
            review_elements = None
            for selector in review_selectors:
                elements = self.page.locator(selector)
                count = await elements.count()
                if count > 0:
                    review_elements = elements
                    print(f"[INFO] Found {count} review elements")
                    break
            
            if not review_elements:
                print("[WARN] No review elements found")
                return reviews
            
            count = await review_elements.count()
            seen_reviews = set()  # Track unique reviews to avoid duplicates
            
            for i in range(count):
                try:
                    review_el = review_elements.nth(i)
                    review_data = await self._extract_single_review(review_el, place_id)
                    if review_data:
                        # Create a unique key for deduplication
                        unique_key = f"{review_data['UserName']}|{review_data['ReviewText'][:100] if review_data['ReviewText'] else ''}"
                        if unique_key not in seen_reviews:
                            seen_reviews.add(unique_key)
                            reviews.append(review_data)
                except Exception as e:
                    continue
            
            print(f"[INFO] Extracted {len(reviews)} unique reviews")
            
        except Exception as e:
            print(f"[ERROR] Failed to extract reviews: {e}")
        
        return reviews
    
    async def _extract_single_review(self, review_el, place_id: str) -> Optional[dict]:
        """
        Extract data from a single review element.
        """
        try:
            review_data = {
                "PlaceID": place_id,
                "LocationLat": self.location_data.get("lat", ""),
                "LocationLong": self.location_data.get("long", ""),
                "LocationName": self.location_data.get("name", ""),
                "LocationReviewsCount": self.location_data.get("reviews_count", ""),
                "LocationRatings": self.location_data.get("rating", ""),
                "UserName": "",
                "ReviewDate": "",
                "ReviewText": "",
                "ReviewRating": ""
            }
            
            # Extract username
            try:
                name_selectors = [
                    'div[class*="d4r55"] span',
                    'button[data-review-id] div:first-child',
                    'a[href*="/contrib/"] div',
                    'div[class*="WNxzHc"] span',
                ]
                for selector in name_selectors:
                    try:
                        name_el = review_el.locator(selector).first
                        if await name_el.is_visible(timeout=500):
                            review_data["UserName"] = await name_el.text_content() or ""
                            if review_data["UserName"]:
                                break
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Extract rating
            try:
                rating_el = review_el.locator('span[role="img"][aria-label*="star"]').first
                if await rating_el.is_visible(timeout=500):
                    aria_label = await rating_el.get_attribute('aria-label')
                    review_data["ReviewRating"] = parse_rating_from_aria(aria_label)
            except Exception:
                pass
            
            # Extract date
            try:
                date_selectors = [
                    'span[class*="rsqaWe"]',
                    'span:has-text("ago")',
                    'span:has-text("month")',
                    'span:has-text("year")',
                    'span:has-text("week")',
                    'span:has-text("day")',
                ]
                for selector in date_selectors:
                    try:
                        date_el = review_el.locator(selector).first
                        if await date_el.is_visible(timeout=500):
                            date_text = await date_el.text_content() or ""
                            if any(word in date_text.lower() for word in ['ago', 'month', 'year', 'week', 'day']):
                                review_data["ReviewDate"] = date_text.strip()
                                break
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Extract review text
            try:
                text_selectors = [
                    'span[class*="wiI7pd"]',
                    'div[class*="MyEned"] span',
                    'div[class*="review-full-text"]',
                ]
                for selector in text_selectors:
                    try:
                        text_el = review_el.locator(selector).first
                        if await text_el.is_visible(timeout=500):
                            review_data["ReviewText"] = (await text_el.text_content() or "").strip()
                            if review_data["ReviewText"]:
                                break
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Only return if we got at least a username or rating
            if review_data["UserName"] or review_data["ReviewRating"]:
                return review_data
            
            return None
            
        except Exception as e:
            return None
    
    async def scrape_place(self, place_id: str) -> list:
        """
        Main method to scrape all reviews for a place.
        
        Args:
            place_id: Google Maps Place ID
            
        Returns:
            List of review dictionaries
        """
        print(f"\n{'='*50}")
        print(f"Scraping Place ID: {place_id}")
        print(f"{'='*50}")
        
        # Navigate to place
        if not await self.navigate_to_place(place_id):
            return []
        
        # Extract location info
        await self.extract_location_info(place_id)
        
        # Click reviews tab
        await self.click_reviews_tab()
        await random_delay(2, 3)
        
        # Scroll to load all reviews
        await self.scroll_to_load_all_reviews()
        
        # Expand truncated reviews
        await self.expand_review_texts()
        await random_delay(1, 2)
        
        # Extract reviews
        reviews = await self.extract_reviews(place_id)
        
        return reviews
