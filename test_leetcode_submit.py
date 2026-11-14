import os
import sys
import urllib.request
import json
import time
from dotenv import load_dotenv

load_dotenv()
LEETCODE_SESSION = os.getenv("LEETCODE_SESSION", "")
CSRF_TOKEN = os.getenv("LEETCODE_CSRFTOKEN", "")

if not LEETCODE_SESSION or not CSRF_TOKEN:
    print("SKIP: LEETCODE_SESSION and LEETCODE_CSRFTOKEN must be configured in environment variables.")
    sys.exit(0)

slug = "combine-two-tables"
url = f"https://leetcode.com/problems/{slug}/submit/"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": f"LEETCODE_SESSION={LEETCODE_SESSION}; csrftoken={CSRF_TOKEN}",
    "x-csrftoken": CSRF_TOKEN,
    "X-CSRFToken": CSRF_TOKEN,
    "Origin": "https://leetcode.com",
    "Referer": f"https://leetcode.com/problems/{slug}/submit/",
    "Content-Type": "application/json"
}

payload = {
    "lang": "pythondata",
    "question_id": "175",
    "typed_code": "import pandas as pd\n\ndef combine_two_tables(person: pd.DataFrame, address: pd.DataFrame) -> pd.DataFrame:\n    return pd.merge(person, address, on='personId', how='left')[['firstName', 'lastName', 'city', 'state']]"
}

print("Posting to submit endpoint:", url)
try:
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        res = json.loads(resp.read().decode('utf-8'))
        print("SUBMIT RESPONSE:", res)
        sub_id = res.get("submission_id")
        if sub_id:
            check_url = f"https://leetcode.com/submissions/detail/{sub_id}/check/"
            for _ in range(10):
                time.sleep(2)
                check_req = urllib.request.Request(check_url, headers=headers)
                with urllib.request.urlopen(check_req, timeout=10) as c_resp:
                    c_res = json.loads(c_resp.read().decode('utf-8'))
                    print("CHECK RESPONSE:", c_res.get("state"), c_res.get("status_msg"))
                    if c_res.get("state") == "SUCCESS":
                        print("FINAL VERDICT:", json.dumps(c_res, indent=2))
                        break
except Exception as e:
    print("ERROR:", e)
