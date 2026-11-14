import os
import sys
import json
import time
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()
session = os.getenv("LEETCODE_SESSION", "")
csrf = os.getenv("LEETCODE_CSRFTOKEN", "")

if not session or not csrf:
    print("SKIP: LEETCODE_SESSION and LEETCODE_CSRFTOKEN must be configured in environment variables.")
    sys.exit(0)

slug = "combine-two-tables"
question_id = "175"
code = "import pandas as pd\n\ndef combine_two_tables(person: pd.DataFrame, address: pd.DataFrame) -> pd.DataFrame:\n    return pd.merge(person, address, on='personId', how='left')[['firstName', 'lastName', 'city', 'state']]"

print("Testing Playwright real account submission...")
with sync_playwright() as p:
    # Launch Chromium browser
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    context.add_cookies([
        {"name": "LEETCODE_SESSION", "value": session, "domain": ".leetcode.com", "path": "/"},
        {"name": "csrftoken", "value": csrf, "domain": ".leetcode.com", "path": "/"}
    ])
    page = context.new_page()
    
    print(f"Navigating to https://leetcode.com/problems/{slug}/...")
    page.goto(f"https://leetcode.com/problems/{slug}/", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    
    # Check if page is loaded and user is logged in
    title = page.title()
    print("Page Title:", title)
    
    # Check userStatus inside browser context
    user_data = page.evaluate("""async () => {
        try {
            const res = await fetch('https://leetcode.com/graphql', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: 'query userStatus { userStatus { username isSignedIn } }' })
            });
            return await res.json();
        } catch (e) {
            return { error: String(e) };
        }
    }""")
    print("USER DATA IN BROWSER:", user_data)
    
    # Post submission from inside page context
    post_res = page.evaluate("""async (args) => {
        try {
            const res = await fetch(`https://leetcode.com/problems/${args.slug}/submit/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'x-csrftoken': args.csrf,
                    'X-CSRFToken': args.csrf
                },
                body: JSON.stringify({
                    lang: 'pythondata',
                    question_id: args.qid,
                    typed_code: args.code
                })
            });
            return await res.json();
        } catch (e) {
            return { error: String(e) };
        }
    }""", {"slug": slug, "qid": question_id, "code": code, "csrf": csrf})
    print("POST SUBMIT RES:", post_res)
    
    sub_id = post_res.get("submission_id")
    if sub_id:
        print(f"Polling submission #{sub_id}...")
        for _ in range(10):
            time.sleep(2)
            check_res = page.evaluate(f"""async () => {{
                const res = await fetch('https://leetcode.com/submissions/detail/{sub_id}/check/');
                return await res.json();
            }}""")
            print("VERDICT CHECK:", check_res.get("state"), check_res.get("status_msg"))
            if check_res.get("state") == "SUCCESS":
                print("🎉 FINAL REAL VERDICT:", json.dumps(check_res, indent=2))
                break
    
    # Navigate to practice history to verify submission appears
    print("Navigating to practice history page...")
    page.goto("https://leetcode.com/progress/?sortBy=lastSubmittedAt-desc", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    history_title = page.title()
    print("History Page Title:", history_title)
    
    browser.close()
