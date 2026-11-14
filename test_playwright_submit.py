import os
import sys
import json
import time
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()
LEETCODE_SESSION = os.getenv("LEETCODE_SESSION", "")
CSRF_TOKEN = os.getenv("LEETCODE_CSRFTOKEN", "")

if not LEETCODE_SESSION or not CSRF_TOKEN:
    print("SKIP: LEETCODE_SESSION and LEETCODE_CSRFTOKEN must be configured in environment variables.")
    sys.exit(0)

slug = "combine-two-tables"
question_id = "175"
code = "import pandas as pd\n\ndef combine_two_tables(person: pd.DataFrame, address: pd.DataFrame) -> pd.DataFrame:\n    return pd.merge(person, address, on='personId', how='left')[['firstName', 'lastName', 'city', 'state']]"

print("Launching Playwright with Chrome channel...")
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    context = browser.new_context()
    context.add_cookies([
        {"name": "LEETCODE_SESSION", "value": LEETCODE_SESSION, "domain": ".leetcode.com", "path": "/"},
        {"name": "csrftoken", "value": CSRF_TOKEN, "domain": ".leetcode.com", "path": "/"}
    ])
    
    page = context.new_page()
    print("Navigating to problem page...")
    page.goto(f"https://leetcode.com/problems/{slug}/", wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    
    # Verify userStatus query inside page context
    user_status = page.evaluate("""async () => {
        const r = await fetch('https://leetcode.com/graphql', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: 'query userStatus { userStatus { username isSignedIn } }' })
        });
        return await r.json();
    }""")
    print("USER STATUS INSIDE PAGE:", user_status)
    
    # Submit code inside page context
    submit_res = page.evaluate("""async (args) => {
        const r = await fetch(`https://leetcode.com/problems/${args.slug}/submit/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'x-csrftoken': args.csrf
            },
            body: JSON.stringify({
                lang: 'pythondata',
                question_id: args.qid,
                typed_code: args.code
            })
        });
        return await r.json();
    }""", {"slug": slug, "qid": question_id, "code": code, "csrf": CSRF_TOKEN})
    
    print("SUBMIT RES INSIDE PAGE:", submit_res)
    sub_id = submit_res.get("submission_id")
    if sub_id:
        print("Polling submission verdict...")
        for _ in range(10):
            time.sleep(2)
            check_res = page.evaluate(f"async () => {{ const r = await fetch('https://leetcode.com/submissions/detail/{sub_id}/check/'); return await r.json(); }}")
            print("CHECK RES:", check_res.get("state"), check_res.get("status_msg"))
            if check_res.get("state") == "SUCCESS":
                print("🎉 FINAL VERDICT:", json.dumps(check_res, indent=2))
                break
    browser.close()
