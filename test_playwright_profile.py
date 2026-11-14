import json
import os
import time
from playwright.sync_api import sync_playwright

user_data_dir = r"C:\Users\bhara\AppData\Local\Google\Chrome\User Data"
print("Launching Chrome with user profile:", user_data_dir)

slug = "combine-two-tables"
question_id = "175"
code = "import pandas as pd\n\ndef combine_two_tables(person: pd.DataFrame, address: pd.DataFrame) -> pd.DataFrame:\n    return pd.merge(person, address, on='personId', how='left')[['firstName', 'lastName', 'city', 'state']]"

try:
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            channel="chrome",
            headless=False,
            args=["--profile-directory=Default"]
        )
        page = context.pages[0] if context.pages else context.new_page()
        print("Navigating to problem page...")
        page.goto(f"https://leetcode.com/problems/{slug}/", wait_until="domcontentloaded")
        page.wait_for_timeout(3000)
        
        user_status = page.evaluate("""async () => {
            const r = await fetch('https://leetcode.com/graphql', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: 'query userStatus { userStatus { username isSignedIn } }' })
            });
            return await r.json();
        }""")
        print("USER STATUS WITH REAL PROFILE:", user_status)
        
        context.close()
except Exception as e:
    print("ERROR:", e)
