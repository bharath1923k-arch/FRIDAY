import json
import time
from playwright.sync_api import sync_playwright

print("Testing Playwright Interactive Login verification...")
with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    
    print("Navigating to https://leetcode.com/accounts/login/...")
    page.goto("https://leetcode.com/accounts/login/", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    
    print("Page Title:", page.title())
    browser.close()
