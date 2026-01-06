"""
Stealth Browser Configuration for Google Maps Scraper
Implements anti-detection measures to avoid bot detection
"""

import random
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from playwright_stealth import Stealth
from fake_useragent import UserAgent

from config import HEADLESS, SLOW_MO, VIEWPORT, PROXY


# List of common screen resolutions to randomize
SCREEN_RESOLUTIONS = [
    {"width": 1920, "height": 1080},
    {"width": 1366, "height": 768},
    {"width": 1536, "height": 864},
    {"width": 1440, "height": 900},
    {"width": 1280, "height": 720},
]

# Common timezones
TIMEZONES = [
    "America/New_York",
    "America/Los_Angeles", 
    "Europe/London",
    "Europe/Paris",
    "Asia/Dubai",
    "Asia/Singapore",
]

# Common locales
LOCALES = ["en-US", "en-GB", "en-AU", "en-CA"]


def get_random_user_agent() -> str:
    """
    Get a random realistic user agent string.
    """
    try:
        ua = UserAgent()
        return ua.chrome  # Use Chrome user agents for best compatibility
    except Exception:
        # Fallback user agents if fake_useragent fails
        fallback_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        ]
        return random.choice(fallback_agents)


def get_random_viewport() -> dict:
    """
    Get a random common screen resolution.
    """
    return random.choice(SCREEN_RESOLUTIONS)


def get_random_timezone() -> str:
    """
    Get a random timezone.
    """
    return random.choice(TIMEZONES)


def get_random_locale() -> str:
    """
    Get a random locale.
    """
    return random.choice(LOCALES)


async def create_stealth_browser(
    headless: bool = None,
    use_proxy: bool = True,
    proxy_config: dict = None
) -> tuple[Browser, BrowserContext, Page]:
    """
    Create a stealth browser with anti-detection measures.
    
    Args:
        headless: Override headless setting from config (None uses config default)
        use_proxy: Whether to use proxy (True by default, set False to disable)
        proxy_config: Custom proxy config, None uses config default
    
    Returns:
        Tuple of (browser, context, page)
    """
    playwright = await async_playwright().start()
    
    # Determine headless mode
    is_headless = headless if headless is not None else HEADLESS
    
    # Build launch options with enhanced stealth
    # Using Chrome browser channel for better stealth in headless mode
    launch_options = {
        "headless": is_headless,
        "slow_mo": SLOW_MO,
        "channel": "chrome",  # Use Chrome for better headless stealth
        "args": [
            "--disable-blink-features=AutomationControlled",
            "--disable-features=IsolateOrigins,site-per-process",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-accelerated-2d-canvas",
            "--no-first-run",
            "--disable-gpu",
            "--window-size=1920,1080",
            "--disable-extensions",
            "--disable-plugins",
            "--disable-infobars",
            "--ignore-certificate-errors",
            "--lang=en-US,en",
        ]
    }
    
    # Add proxy if enabled
    proxy = proxy_config if proxy_config is not None else PROXY
    if use_proxy and proxy is not None:
        launch_options["proxy"] = proxy
    
    # Launch browser
    browser = await playwright.chromium.launch(**launch_options)
    
    # Get random configurations
    user_agent = get_random_user_agent()
    viewport = get_random_viewport()
    timezone = get_random_timezone()
    locale = get_random_locale()
    
    # Create stealth context manager
    stealth = Stealth()
    
    # Create context with stealth settings
    context = await browser.new_context(
        user_agent=user_agent,
        viewport=viewport,
        locale=locale,
        timezone_id=timezone,
        permissions=["geolocation"],
        geolocation={"latitude": 25.2048, "longitude": 55.2708},  # Dubai coordinates
        color_scheme="light",
        java_script_enabled=True,
        has_touch=False,
        is_mobile=False,
    )
    
    # Apply stealth to context
    await stealth.apply_stealth_async(context)
    
    # Create new page
    page = await context.new_page()
    
    # Additional stealth: Override navigator.webdriver
    await page.add_init_script("""
        // Override webdriver property
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        
        // Override plugins to look like a real browser
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5]
        });
        
        // Override languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en']
        });
        
        // Override platform
        Object.defineProperty(navigator, 'platform', {
            get: () => 'Win32'
        });
        
        // Remove automation-related properties
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
    """)
    
    return playwright, browser, context, page


async def close_browser(playwright, browser: Browser) -> None:
    """
    Properly close the browser and playwright instance.
    """
    await browser.close()
    await playwright.stop()
