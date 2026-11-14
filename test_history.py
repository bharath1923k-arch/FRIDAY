import os
import json
import urllib.request
from backend.leetcode_service import BROWSER_HEADERS

endpoints = [
    ("REST submissions", "https://leetcode.com/api/submissions/?offset=0&limit=20", None),
    ("GraphQL recentSubmissionList", "https://leetcode.com/graphql", {"query": "query recentSubmissionList($username: String!, $limit: Int) { recentSubmissionList(username: $username, limit: $limit) { id title titleSlug statusDisplay lang timestamp url } }", "variables": {"username": "bharath", "limit": 10}}),
    ("GraphQL userStatus", "https://leetcode.com/graphql", {"query": "query userStatus { userStatus { username isSignedIn isPremium } }"}),
]

for name, url, payload in endpoints:
    print("=== Testing:", name)
    try:
        headers = {**BROWSER_HEADERS}
        data = None
        if payload:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            res = json.loads(resp.read().decode('utf-8'))
            print("SUCCESS:", json.dumps(res, indent=2)[:500])
    except Exception as e:
        print("ERROR:", e)
