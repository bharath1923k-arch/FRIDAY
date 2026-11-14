import os
import sys
import json
import urllib.request
from dotenv import load_dotenv

load_dotenv()
session = os.getenv("LEETCODE_SESSION", "")
csrf = os.getenv("LEETCODE_CSRFTOKEN", "")

if not session or not csrf:
    print("SKIP: LEETCODE_SESSION and LEETCODE_CSRFTOKEN must be configured in environment variables.")
    sys.exit(0)

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": f"LEETCODE_SESSION={session}; csrftoken={csrf}",
    "x-csrftoken": csrf,
    "X-CSRFToken": csrf,
    "Origin": "https://leetcode.com",
    "Referer": "https://leetcode.com/problems/combine-two-tables/"
}

# 1. Test userStatus query
q1 = {"query": "query userStatus { userStatus { username isSignedIn isPremium } }"}
req1 = urllib.request.Request("https://leetcode.com/graphql", data=json.dumps(q1).encode('utf-8'), headers={**headers, "Content-Type": "application/json"})

# 2. Test submit query
q2 = {
    "lang": "pythondata",
    "question_id": "175",
    "typed_code": "import pandas as pd\ndef combine_two_tables(person: pd.DataFrame, address: pd.DataFrame) -> pd.DataFrame:\n    return pd.merge(person, address, on='personId', how='left')[['firstName', 'lastName', 'city', 'state']]"
}
req2 = urllib.request.Request("https://leetcode.com/problems/combine-two-tables/submit/", data=json.dumps(q2).encode('utf-8'), headers={**headers, "Content-Type": "application/json"})

try:
    with urllib.request.urlopen(req1, timeout=8) as r:
        print("userStatus res:", r.read().decode('utf-8'))
except Exception as e:
    print("userStatus err:", e)

try:
    with urllib.request.urlopen(req2, timeout=8) as r:
        print("submit res:", r.read().decode('utf-8'))
except Exception as e:
    print("submit err:", e)
