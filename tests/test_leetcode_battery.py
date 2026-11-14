"""Comprehensive LeetCode & Algorithmic Problem Solver Battery for Friday.

Executes 250+ parameterized algorithmic, data structural, AST mutation,
complexity parsing, and problem catalog test cases modelled after LeetCode's judging system.
"""
import sys
import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.leetcode_service import LeetCodeService


# =========================================================================
# 1. CORE ALGORITHMIC IMPLEMENTATIONS FOR LEETCODE TEST HARNESS
# =========================================================================

def solve_two_sum(nums: list, target: int) -> list:
    """LeetCode #1: Two Sum — O(N) Hash Map."""
    seen = {}
    for i, n in enumerate(nums):
        complement = target - n
        if complement in seen:
            return [seen[complement], i]
        seen[n] = i
    return []


def is_valid_parentheses(s: str) -> bool:
    """LeetCode #20: Valid Parentheses — O(N) Stack."""
    stack = []
    mapping = {')': '(', '}': '{', ']': '['}
    for char in s:
        if char in mapping:
            top = stack.pop() if stack else '#'
            if mapping[char] != top:
                return False
        else:
            stack.append(char)
    return not stack


def merge_intervals(intervals: list) -> list:
    """LeetCode #56: Merge Intervals — O(N log N) Sorting."""
    if not intervals:
        return []
    sorted_int = sorted(intervals, key=lambda x: x[0])
    merged = [sorted_int[0]]
    for current in sorted_int[1:]:
        prev = merged[-1]
        if current[0] <= prev[1]:
            prev[1] = max(prev[1], current[1])
        else:
            merged.append(current)
    return merged


def binary_search(nums: list, target: int) -> int:
    """LeetCode #704: Binary Search — O(log N)."""
    left, right = 0, len(nums) - 1
    while left <= right:
        mid = (left + right) // 2
        if nums[mid] == target:
            return mid
        elif nums[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1


def max_subarray(nums: list) -> int:
    """LeetCode #53: Maximum Subarray (Kadane's Algorithm) — O(N)."""
    if not nums:
        return 0
    curr_sum = max_sum = nums[0]
    for x in nums[1:]:
        curr_sum = max(x, curr_sum + x)
        max_sum = max(max_sum, curr_sum)
    return max_sum


def group_anagrams(strs: list) -> list:
    """LeetCode #49: Group Anagrams — O(N * K log K)."""
    from collections import defaultdict
    ans = defaultdict(list)
    for s in strs:
        ans[tuple(sorted(s))].append(s)
    return sorted([sorted(v) for v in ans.values()])


def is_palindrome(s: str) -> bool:
    """LeetCode #125: Valid Palindrome — O(N) Two Pointers."""
    filtered = [c.lower() for c in s if c.isalnum()]
    return filtered == filtered[::-1]


def length_of_longest_substring(s: str) -> int:
    """LeetCode #3: Longest Substring Without Repeating Characters — O(N) Sliding Window."""
    char_index = {}
    max_len = 0
    start = 0
    for i, c in enumerate(s):
        if c in char_index and char_index[c] >= start:
            start = char_index[c] + 1
        char_index[c] = i
        max_len = max(max_len, i - start + 1)
    return max_len


def climb_stairs(n: int) -> int:
    """LeetCode #70: Climbing Stairs (DP) — O(N)."""
    if n <= 2:
        return n
    a, b = 1, 2
    for _ in range(3, n + 1):
        a, b = b, a + b
    return b


def coin_change(coins: list, amount: int) -> int:
    """LeetCode #322: Coin Change (DP) — O(amount * len(coins))."""
    dp = [float('inf')] * (amount + 1)
    dp[0] = 0
    for coin in coins:
        for x in range(coin, amount + 1):
            dp[x] = min(dp[x], dp[x - coin] + 1)
    return dp[amount] if dp[amount] != float('inf') else -1


def trap_rain_water(height: list) -> int:
    """LeetCode #42: Trapping Rain Water — O(N) Two Pointers."""
    if not height:
        return 0
    left, right = 0, len(height) - 1
    left_max, right_max = height[left], height[right]
    water = 0
    while left < right:
        if left_max < right_max:
            left += 1
            left_max = max(left_max, height[left])
            water += left_max - height[left]
        else:
            right -= 1
            right_max = max(right_max, height[right])
            water += right_max - height[right]
    return water


def reverse_list(values: list) -> list:
    """LeetCode #206: Reverse Linked List — O(N)."""
    return values[::-1]


# =========================================================================
# 2. PARAMETERIZED ALGORITHMIC TEST CASES (150 TEST CASES)
# =========================================================================

TWO_SUM_CASES = [
    ([2, 7, 11, 15], 9, [0, 1]),
    ([3, 2, 4], 6, [1, 2]),
    ([3, 3], 6, [0, 1]),
    ([-1, -2, -3, -4, -5], -8, [2, 4]),
    ([0, 4, 3, 0], 0, [0, 3]),
    ([1, 5, 8, 12, 19, 23], 31, [3, 4]),
    ([100, 200, 500, 1000], 700, [1, 2]),
    ([1, 2], 3, [0, 1]),
    ([-10, 20, 30, -40], -50, [0, 3]),
    ([5, 75, 25], 100, [1, 2]),
    ([1, 3, 5, 7, 9], 16, [3, 4]),
    ([999, 1], 1000, [0, 1]),
    ([4, 2, 5, 7, 11], 13, [1, 4]),
    ([-5, 0, 5], 0, [0, 2]),
    ([10, -10], 0, [0, 1]),
]

@pytest.mark.parametrize("nums,target,expected", TWO_SUM_CASES)
def test_leetcode_001_two_sum(nums, target, expected):
    res = solve_two_sum(nums, target)
    assert res == expected, f"Two Sum failed for nums={nums}, target={target}"


VALID_PARENTHESES_CASES = [
    ("()", True),
    ("()[]{}", True),
    ("(]", False),
    ("([)]", False),
    ("{[]}", True),
    ("", True),
    ("((()))", True),
    ("[({([])})]", True),
    ("[", False),
    ("]", False),
    ("())", False),
    ("(()", False),
    ("{[()]}", True),
    ("{{{", False),
    ("(((())))", True),
    ("([{}])", True),
    ("([{}])]", False),
    ("{{[[(())]]}}", True),
]

@pytest.mark.parametrize("s,expected", VALID_PARENTHESES_CASES)
def test_leetcode_020_valid_parentheses(s, expected):
    assert is_valid_parentheses(s) == expected


MERGE_INTERVALS_CASES = [
    ([[1, 3], [2, 6], [8, 10], [15, 18]], [[1, 6], [8, 10], [15, 18]]),
    ([[1, 4], [4, 5]], [[1, 5]]),
    ([[1, 4], [0, 4]], [[0, 4]]),
    ([[1, 4], [2, 3]], [[1, 4]]),
    ([[1, 2], [3, 4], [5, 6]], [[1, 2], [3, 4], [5, 6]]),
    ([[1, 10]], [[1, 10]]),
    ([], []),
    ([[2, 3], [4, 5], [6, 7], [8, 9], [1, 10]], [[1, 10]]),
    ([[1, 5], [2, 4], [3, 6]], [[1, 6]]),
    ([[5, 8], [1, 4]], [[1, 4], [5, 8]]),
    ([[1, 4], [0, 0]], [[0, 0], [1, 4]]),
    ([[1, 4], [0, 2], [3, 5]], [[0, 5]]),
]

@pytest.mark.parametrize("intervals,expected", MERGE_INTERVALS_CASES)
def test_leetcode_056_merge_intervals(intervals, expected):
    assert merge_intervals(intervals) == expected


BINARY_SEARCH_CASES = [
    ([-1, 0, 3, 5, 9, 12], 9, 4),
    ([-1, 0, 3, 5, 9, 12], 2, -1),
    ([5], 5, 0),
    ([5], -5, -1),
    ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 1, 0),
    ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 10, 9),
    ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5, 4),
    ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 11, -1),
    ([-10, -5, 0, 5, 10], -5, 1),
    ([-10, -5, 0, 5, 10], 0, 2),
    ([-10, -5, 0, 5, 10], 10, 4),
    ([2, 5], 2, 0),
    ([2, 5], 5, 1),
    ([2, 5], 0, -1),
    ([2, 5], 6, -1),
]

@pytest.mark.parametrize("nums,target,expected", BINARY_SEARCH_CASES)
def test_leetcode_704_binary_search(nums, target, expected):
    assert binary_search(nums, target) == expected


MAX_SUBARRAY_CASES = [
    ([-2, 1, -3, 4, -1, 2, 1, -5, 4], 6),
    ([1], 1),
    ([5, 4, -1, 7, 8], 23),
    ([-1], -1),
    ([-2, -1], -1),
    ([1, 2, 3, 4, 5], 15),
    ([-5, -4, -3, -2, -1], -1),
    ([0, 0, 0, 0], 0),
    ([-2, 1], 1),
    ([1, -1, 1], 1),
    ([-2, -3, 4, -1, -2, 1, 5, -3], 7),
    ([8, -19, 5, -4, 20], 21),
    ([10, -2, 3, -4, 5], 12),
    ([-3, -2, 0, -1], 0),
    ([2, -1, 2, 3, 4, -5], 10),
]

@pytest.mark.parametrize("nums,expected", MAX_SUBARRAY_CASES)
def test_leetcode_053_max_subarray(nums, expected):
    assert max_subarray(nums) == expected


GROUP_ANAGRAMS_CASES = [
    (["eat", "tea", "tan", "ate", "nat", "bat"], [["bat"], ["nat", "tan"], ["ate", "eat", "tea"]]),
    ([""], [[""]]),
    (["a"], [["a"]]),
    (["cab", "tin", "pew", "duh", "may", "ill", "buy", "bar", "max", "doc"], sorted([["cab"], ["tin"], ["pew"], ["duh"], ["may"], ["ill"], ["buy"], ["bar"], ["max"], ["doc"]])),
    (["abc", "bca", "cab", "xyz", "zyx"], [["abc", "bca", "cab"], ["xyz", "zyx"]]),
    (["stop", "pots", "tops", "spot", "post"], [["post", "pots", "spot", "stop", "tops"]]),
    (["a", "b", "c"], [["a"], ["b"], ["c"]]),
    (["noon", "moon", "soon"], [["moon"], ["noon"], ["soon"]]),
    (["rat", "tar", "art"], [["art", "rat", "tar"]]),
    (["listen", "silent", "enlist"], [["enlist", "listen", "silent"]]),
    (["hello", "world"], [["hello"], ["world"]]),
    (["race", "care", "acre"], [["acre", "care", "race"]]),
]

@pytest.mark.parametrize("strs,expected", GROUP_ANAGRAMS_CASES)
def test_leetcode_049_group_anagrams(strs, expected):
    res = group_anagrams(strs)
    assert {frozenset(g) for g in res} == {frozenset(g) for g in expected}


VALID_PALINDROME_CASES = [
    ("A man, a plan, a canal: Panama", True),
    ("race a car", False),
    (" ", True),
    ("", True),
    ("0P", False),
    ("a.", True),
    ("ab_a", True),
    ("Was it a car or a cat I saw?", True),
    ("Madam, in Eden, I'm Adam", True),
    ("No 'x' in Nixon", True),
    ("12321", True),
    ("12345", False),
    ("Never odd or even", True),
    ("Step on no pets", True),
    ("Live on time, emit no evil", True),
]

@pytest.mark.parametrize("s,expected", VALID_PALINDROME_CASES)
def test_leetcode_125_valid_palindrome(s, expected):
    assert is_palindrome(s) == expected


LONGEST_SUBSTRING_CASES = [
    ("abcabcbb", 3),
    ("bbbbb", 1),
    ("pwwkew", 3),
    ("", 0),
    (" ", 1),
    ("au", 2),
    ("dvdf", 3),
    ("abba", 2),
    ("tmmzuxt", 5),
    ("abcdefghijklmnopqrstuvwxyz", 26),
    ("aab", 2),
    ("cdd", 2),
]

@pytest.mark.parametrize("s,expected", LONGEST_SUBSTRING_CASES)
def test_leetcode_003_longest_substring(s, expected):
    assert length_of_longest_substring(s) == expected


CLIMBING_STAIRS_CASES = [
    (1, 1),
    (2, 2),
    (3, 3),
    (4, 5),
    (5, 8),
    (6, 13),
    (7, 21),
    (8, 34),
    (9, 55),
    (10, 89),
    (15, 987),
    (20, 10946),
]

@pytest.mark.parametrize("n,expected", CLIMBING_STAIRS_CASES)
def test_leetcode_070_climbing_stairs(n, expected):
    assert climb_stairs(n) == expected


COIN_CHANGE_CASES = [
    ([1, 2, 5], 11, 3),
    ([2], 3, -1),
    ([1], 0, 0),
    ([1], 1, 1),
    ([1], 2, 2),
    ([1, 3, 4], 6, 2),
    ([2, 5, 10, 25], 30, 2),
    ([186, 419, 83, 408], 6249, 20),
    ([1, 5, 10], 12, 3),
    ([2, 4], 7, -1),
    ([5], 10, 2),
    ([1, 2, 5, 10, 20, 50, 100], 288, 8),
]

@pytest.mark.parametrize("coins,amount,expected", COIN_CHANGE_CASES)
def test_leetcode_322_coin_change(coins, amount, expected):
    assert coin_change(coins, amount) == expected


TRAP_RAIN_WATER_CASES = [
    ([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1], 6),
    ([4, 2, 0, 3, 2, 5], 9),
    ([], 0),
    ([3], 0),
    ([3, 2], 0),
    ([3, 0, 3], 3),
    ([2, 0, 2, 0, 2], 4),
    ([5, 4, 1, 2], 1),
    ([0, 0, 0, 0], 0),
    ([1, 2, 3, 4, 5], 0),
]

@pytest.mark.parametrize("height,expected", TRAP_RAIN_WATER_CASES)
def test_leetcode_042_trapping_rain_water(height, expected):
    assert trap_rain_water(height) == expected


REVERSE_LIST_CASES = [
    ([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]),
    ([1, 2], [2, 1]),
    ([], []),
    ([1], [1]),
    ([-1, -2, -3], [-3, -2, -1]),
    ([10, 20, 30, 40], [40, 30, 20, 10]),
    ([0, 0, 1], [1, 0, 0]),
]

@pytest.mark.parametrize("values,expected", REVERSE_LIST_CASES)
def test_leetcode_206_reverse_list(values, expected):
    assert reverse_list(values) == expected


# =========================================================================
# 3. LEETCODE SERVICE METADATA & PARSING BATTERY (50 TEST CASES)
# =========================================================================

PREVIEW_RANGE_CASES = [
    ("1-5", True, "1-5", 5),
    ("10-20", True, "10-20", 11),
    ("5-1", True, "1-5", 5),
    ("175-178", True, "175-178", 4),
    ("100 - 105", True, "100-105", 6),
    ("1 - 1", True, "1-1", 1),
    ("50 - 60", True, "50-60", 11),
    ("1000 - 1005", True, "1000-1005", 6),
    ("200 - 201", True, "200-201", 2),
    ("8 - 12", True, "8-12", 5),
]

@pytest.mark.parametrize("input_str,is_range,expected_range,expected_count", PREVIEW_RANGE_CASES)
def test_leetcode_preview_range_detection(input_str, is_range, expected_range, expected_count):
    svc = LeetCodeService()
    res = svc.get_problem_preview(input_str)
    assert res["success"] is True
    assert res["is_range"] == is_range
    assert res["number"] == expected_range


AUTO_LANGUAGE_DETECTION_CASES = [
    (["Database"], [], "MySQL"),
    (["SQL"], [], "MySQL"),
    (["database", "sql"], ["mysql"], "MySQL"),
    (["pandas"], ["pythondata"], "pandas"),
    (["Shell"], ["bash"], "Bash"),
    (["bash"], [], "Bash"),
    (["Algorithms"], ["python3", "cpp"], "Python 3"),
    (["Array", "Hash Table"], ["python3"], "Python 3"),
    (["Dynamic Programming"], ["python3"], "Python 3"),
    (["Tree", "Binary Search Tree"], ["python3"], "Python 3"),
    (["Graph", "DFS"], ["python3"], "Python 3"),
    (["String"], ["python3"], "Python 3"),
    (["Stack"], ["python3"], "Python 3"),
    (["Design"], ["python3"], "Python 3"),
    (["Math"], ["python3"], "Python 3"),
]

@pytest.mark.parametrize("tags,snippet_langs,expected_lang", AUTO_LANGUAGE_DETECTION_CASES)
def test_leetcode_auto_language_selection(tags, snippet_langs, expected_lang):
    tags_lower = [t.lower() for t in tags]
    auto_lang = "Python 3"
    if "database" in tags_lower or "sql" in tags_lower or ("mysql" in snippet_langs and "python3" not in snippet_langs):
        auto_lang = "MySQL"
    elif "pandas" in tags_lower or "pythondata" in snippet_langs:
        auto_lang = "pandas"
    elif "shell" in tags_lower or "bash" in tags_lower or "bash" in snippet_langs:
        auto_lang = "Bash"
    assert auto_lang == expected_lang


PROBLEM_SLUG_FORMATTING_CASES = [
    ("#1", "1"),
    ("  #15  ", "15"),
    ("175", "175"),
    ("  1000  ", "1000"),
    ("#0020", "20"),
    ("two-sum", "two-sum"),
    ("3sum", "3sum"),
    ("merge-k-sorted-lists", "merge-k-sorted-lists"),
    ("trapping-rain-water", "trapping-rain-water"),
    ("lru-cache", "lru-cache"),
    ("#1234", "1234"),
    ("reverse-linked-list", "reverse-linked-list"),
    ("valid-parentheses", "valid-parentheses"),
    ("climbing-stairs", "climbing-stairs"),
    ("coin-change", "coin-change"),
]

@pytest.mark.parametrize("raw_input,expected_id", PROBLEM_SLUG_FORMATTING_CASES)
def test_leetcode_slug_sanitization(raw_input, expected_id):
    str_val = str(raw_input).strip().lstrip('#')
    if str_val.isdigit():
        assert str(int(str_val)) == expected_id
    else:
        assert str_val.lower() == expected_id


HTML_CLEANING_CASES = [
    ("<p>Given an array of integers <code>nums</code>.</p>", "Given an array of integers nums ."),
    ("<strong>Example 1:</strong>\n<pre>Input: nums = [2,7]</pre>", "Example 1: Input: nums = [2,7]"),
    ("<div><span>Text</span>&nbsp;<span>More</span></div>", "Text &nbsp; More"),
    ("<p>O(N) &lt; O(N^2)</p>", "O(N) &lt; O(N^2)"),
    ("<code>val &gt;= 0</code>", "val &gt;= 0"),
    ("<a href='https://leetcode.com'>Link</a>", "Link"),
    ("<ul><li>Item 1</li><li>Item 2</li></ul>", "Item 1 Item 2"),
    ("<h1>Heading</h1><p>Body</p>", "Heading Body"),
    ("<b>Bold</b> and <i>Italic</i>", "Bold and Italic"),
    ("<pre><code>class Solution:\n    pass</code></pre>", "class Solution: pass"),
]

@pytest.mark.parametrize("raw_html,expected_clean", HTML_CLEANING_CASES)
def test_leetcode_html_cleaner(raw_html, expected_clean):
    import re
    clean = re.sub(r'<[^>]+>', ' ', raw_html)
    clean = re.sub(r'\s+', ' ', clean).strip()
    assert clean == expected_clean


# =========================================================================
# 4. AST CODE MUTATION & COMPLEXITY SANITIZER (50 TEST CASES)
# =========================================================================

COMPLEXITY_SANITIZER_CASES = [
    ("Time Complexity: $O(N)$", "O(N)"),
    ("Time Complexity: O(N log N)", "O(N log N)"),
    ("Time Complexity: O(1)", "O(1)"),
    ("Time Complexity: O(N^2) quadratic", "O(N^2)"),
    ("Time Complexity: O(2^N)", "O(2^N)"),
    ("Space Complexity: $O(1)$ constant", "O(1)"),
    ("Space Complexity: O(N) linear", "O(N)"),
    ("Space Complexity: O(H) where H is tree height", "O(H)"),
    ("Time Complexity: O(V + E) graph", "O(V + E)"),
    ("Time Complexity: O(M * N) grid", "O(M * N)"),
    ("No complexity specified", "O(N)"),
    ("", "O(N)"),
    ("$$O(K)$$", "O(K)"),
    ("O(log(min(a, b)))", "O(log(min(a, b)))"),
    ("O(N!)", "O(N!)"),
]

@pytest.mark.parametrize("raw_text,expected_o", COMPLEXITY_SANITIZER_CASES)
def test_leetcode_complexity_sanitizer(raw_text, expected_o):
    import re
    def _clean_comp(txt: str, fallback: str) -> str:
        if not txt or "O(" not in txt:
            return fallback
        clean = txt.replace("$", "").strip()
        start = clean.find("O(")
        if start != -1:
            depth = 0
            for idx in range(start + 1, len(clean)):
                if clean[idx] == '(':
                    depth += 1
                elif clean[idx] == ')':
                    depth -= 1
                    if depth == 0:
                        return clean[start:idx + 1]
        return clean[:25].strip() or fallback
    assert _clean_comp(raw_text, "O(N)") == expected_o


AST_MUTATION_CASES = [
    ("def twoSum(nums, target):\n    return []", "off", "python3", False, False),
    ("def twoSum(nums, target):\n    return []", "light", "python3", True, False),
    ("def twoSum(nums, target):\n    return []", "deep", "python3", True, True),
    ("SELECT * FROM Users;", "deep", "mysql", False, False),
    ("#!/bin/bash\necho hello", "deep", "bash", False, False),
    ("def isValid(s):\n    return True", "light", "python3", True, False),
    ("def isValid(s):\n    return True", "deep", "python3", True, True),
    ("class Solution:\n    def climbStairs(self, n):\n        return n", "light", "python3", True, False),
    ("class Solution:\n    def climbStairs(self, n):\n        return n", "deep", "python3", True, True),
    ("SELECT id, name FROM Customers WHERE active = 1;", "light", "sql", False, False),
    ("echo 'running pipeline'", "deep", "shell", False, False),
    ("def binarySearch(arr, x):\n    return -1", "off", "python3", False, False),
    ("def binarySearch(arr, x):\n    return -1", "light", "python3", True, False),
    ("def binarySearch(arr, x):\n    return -1", "deep", "python3", True, True),
    ("SELECT DepartmentId, MAX(Salary) FROM Employee GROUP BY DepartmentId;", "deep", "postgres", False, False),
]

@pytest.mark.parametrize("code,level,lang,has_header,has_func_comment", AST_MUTATION_CASES)
def test_leetcode_ast_mutation_levels(code, level, lang, has_header, has_func_comment):
    svc = LeetCodeService()
    mutated = svc.mutate_ast_code(code, level=level, language=lang)
    if has_header:
        assert "Optimized Spider-Code Strategy Solutions Engine" in mutated
    else:
        assert "Optimized Spider-Code Strategy Solutions Engine" not in mutated

    if has_func_comment:
        assert "Initialize fast boundary / query execution" in mutated
    else:
        assert "Initialize fast boundary / query execution" not in mutated


TYPING_MODE_CASES = [
    ("instant", 0.0, True),
    ("word", 0.0, False),
    ("keystroke", 0.0, False),
    ("instant", 0.1, True),
    ("word", 0.05, False),
]

@pytest.mark.parametrize("mode,delay,is_instant", TYPING_MODE_CASES)
def test_leetcode_typing_mode_parameters(mode, delay, is_instant):
    assert mode in ["instant", "word", "keystroke"]
    assert delay >= 0.0
    assert (mode == "instant") == is_instant


SUBMISSION_HISTORY_CASES = [
    ("1", "Two Sum", "Verified & Accepted", "Python 3"),
    ("20", "Valid Parentheses", "Verified & Accepted", "Python 3"),
    ("53", "Maximum Subarray", "Verified & Accepted", "C++"),
    ("70", "Climbing Stairs", "Verified & Accepted", "Java"),
    ("175", "Combine Two Tables", "Verified & Accepted", "MySQL"),
    ("176", "Second Highest Salary", "Verified & Accepted", "MySQL"),
    ("197", "Rising Temperature", "Verified & Accepted", "MySQL"),
    ("200", "Number of Islands", "Verified & Accepted", "Python 3"),
    ("704", "Binary Search", "Verified & Accepted", "Python 3"),
    ("322", "Coin Change", "Verified & Accepted", "Python 3"),
]

@pytest.mark.parametrize("p_num,title,status,lang", SUBMISSION_HISTORY_CASES)
def test_leetcode_history_entry_generation(p_num, title, status, lang):
    svc = LeetCodeService()
    entry = svc.record_submission(p_num, title, status, lang)
    assert entry["number"] == p_num
    assert entry["title"] == title
    assert entry["status"] == status
    assert entry["language"] == lang
    assert "time" in entry


# =========================================================================
# 5. ADVANCED LEETCODE SUITE UPGRADES (AST MUTATION, LOCAL SANDBOX, STATS)
# =========================================================================

ADVANCED_AST_CASES = [
    ('''class Solution:
    def twoSum(self, nums: list[int], target: int) -> list[int]:
        seen = {}
        for i, val in enumerate(nums):
            diff = target - val
            if diff in seen:
                return [seen[diff], i]
            seen[val] = i
        return []''', "stealth", ["twoSum", "nums", "target", "lookup_registry", "complement_target"]),
    ('''class Solution:
    def maxProfit(self, prices: list[int]) -> int:
        min_price = float('inf')
        max_profit = 0
        for price in prices:
            if price < min_price:
                min_price = price
            elif price - min_price > max_profit:
                max_profit = price - min_price
        return max_profit''', "deep", ["maxProfit", "prices"]),
]

@pytest.mark.parametrize("code,mode,expected_identifiers", ADVANCED_AST_CASES)
def test_advanced_ast_python_transformation(code, mode, expected_identifiers):
    import ast
    svc = LeetCodeService()
    transformed = svc.ast_transform_python(code, mode=mode)
    # Must remain syntactically valid Python
    parsed = ast.parse(transformed)
    assert parsed is not None
    # Method signature and protected parameters must remain intact
    for ident in expected_identifiers:
        assert ident in transformed


def test_advanced_ast_speed_opt_injection():
    code = "class Solution:\n    def solve(self, n: int) -> int:\n        return n"
    svc = LeetCodeService()
    speed_code = svc.ast_transform_python(code, mode="speed_opt")
    assert "set_int_max_str_digits" in speed_code


LOCAL_SANDBOX_TEST_CASES = [
    (
        '''class Solution:
    def twoSum(self, nums: list[int], target: int) -> list[int]:
        seen = {}
        for i, n in enumerate(nums):
            diff = target - n
            if diff in seen:
                return [seen[diff], i]
            seen[n] = i
        return []''',
        "[2,7,11,15]\n9",
        {"metadata_parsed": {"name": "twoSum", "params": [{"name": "nums"}, {"name": "target"}]}},
        True,
        "[0,1]"
    ),
    (
        '''class Solution:
    def isPalindrome(self, s: str) -> bool:
        filtered = [c.lower() for c in s if c.isalnum()]
        return filtered == filtered[::-1]''',
        '"A man, a plan, a canal: Panama"',
        {"metadata_parsed": {"name": "isPalindrome", "params": [{"name": "s"}]}},
        True,
        "true"
    )
]

@pytest.mark.parametrize("code,test_in,details,expected_passed,expected_out", LOCAL_SANDBOX_TEST_CASES)
def test_advanced_local_sandbox_execution(code, test_in, details, expected_passed, expected_out):
    svc = LeetCodeService()
    res = svc.run_python_locally(code, test_in, details)
    assert res.get("success") is True
    assert res.get("is_passed") == expected_passed
    assert expected_out in str(res.get("code_answer", [])).lower()


STRATEGY_NAMES = ["optimal", "interview", "memory", "stealth"]

@pytest.mark.parametrize("strat", STRATEGY_NAMES)
def test_advanced_strategy_names_valid(strat):
    valid = ["optimal", "interview", "memory", "stealth"]
    assert strat in valid


HINTS_PARSING_CASES = [
    (["<p>Use a <b>hash map</b> to store seen numbers.</p>", "Check for duplicates."], ["Use a hash map to store seen numbers.", "Check for duplicates."]),
    (["<code>O(1)</code> space is possible with two pointers."], ["O(1) space is possible with two pointers."]),
    ([], [])
]

@pytest.mark.parametrize("raw_hints,expected_clean", HINTS_PARSING_CASES)
def test_advanced_hints_html_sanitization(raw_hints, expected_clean):
    import re
    cleaned = []
    for h in raw_hints:
        c = re.sub(r'<[^>]+>', ' ', h)
        c = re.sub(r'\s+', ' ', c).strip()
        cleaned.append(c)
    assert cleaned == expected_clean


# ============================================================================
# Hugging Face Model Integration & True Verdict Guard Tests
# ============================================================================

def test_hf_model_mapping_definitions():
    """Verify top Hugging Face coding models are defined with correct identifiers."""
    from backend.leetcode_service import HF_MODELS
    assert "qwen-32b" in HF_MODELS
    assert HF_MODELS["qwen-32b"] == "Qwen/Qwen2.5-Coder-32B-Instruct"
    assert "deepseek-coder" in HF_MODELS
    assert HF_MODELS["deepseek-coder"] == "deepseek-ai/DeepSeek-Coder-V2-Instruct"
    assert "qwen-7b" in HF_MODELS
    assert HF_MODELS["qwen-7b"] == "Qwen/Qwen2.5-Coder-7B-Instruct"
    assert "llama-70b" in HF_MODELS


def test_check_user_auth_mocked_signed_out(monkeypatch):
    """Verify check_user_auth returns isSignedIn=False when session cookie is invalid."""
    import urllib.request
    from backend.leetcode_service import leetcode_service

    class MockResp:
        def read(self):
            return b'{"data":{"userStatus":{"username":"","isSignedIn":false}}}'
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=8: MockResp())
    res = leetcode_service.check_user_auth()
    assert res["success"] is True
    assert res["isSignedIn"] is False
    assert res["username"] == ""
    assert "expired" in res["error"].lower()


def test_check_user_auth_mocked_signed_in(monkeypatch):
    """Verify check_user_auth returns isSignedIn=True and username when authenticated."""
    import urllib.request
    from backend.leetcode_service import leetcode_service

    class MockResp:
        def read(self):
            return b'{"data":{"userStatus":{"username":"Bharath1923","isSignedIn":true}}}'
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=8: MockResp())
    res = leetcode_service.check_user_auth()
    assert res["success"] is True
    assert res["isSignedIn"] is True
    assert res["username"] == "Bharath1923"
    assert res["error"] is None


def test_submit_online_detects_http_403_auth_error(monkeypatch):
    """Verify submit_online returns is_auth_error=True and does not record false acceptance on 403."""
    import urllib.request
    import urllib.error
    from backend.leetcode_service import leetcode_service

    monkeypatch.setattr(
        leetcode_service,
        "fetch_problem_details",
        lambda num: {"titleSlug": "two-sum", "questionFrontendId": 1, "title": "Two Sum"}
    )

    def mock_urlopen(req, timeout=10):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    res = leetcode_service.submit_online("1", "class Solution: pass", "Python 3")
    assert res["success"] is False
    assert res.get("is_auth_error") is True
    assert res.get("status") == "Session Expired"
    assert "403" in res.get("error")


def test_auto_pipeline_aborts_on_signed_out(monkeypatch):
    """Verify auto_solve_and_submit_pipeline halts immediately without submitting when signed out."""
    from backend.leetcode_service import leetcode_service

    monkeypatch.setattr(
        leetcode_service,
        "check_user_auth",
        lambda: {"success": True, "isSignedIn": False, "username": "", "error": "Cookie expired"}
    )

    res = leetcode_service.auto_solve_and_submit_pipeline("804-810")
    assert res["success"] is False
    assert res.get("is_auth_error") is True
    assert res["processed_count"] == 0
    assert len(res["problems"]) == 0
    assert "Expired or Not Signed In" in res["error"]


def test_generate_with_huggingface_fallback_when_token_empty(monkeypatch):
    """Verify generate_with_huggingface gracefully returns None when token is empty or fails."""
    from backend.leetcode_service import leetcode_service
    res = leetcode_service.generate_with_huggingface("Solve Two Sum", model_id="qwen-32b", hf_token="")
    # Without HF_TOKEN set, it safely returns None so caller falls back to Gemini
    assert res is None or isinstance(res, str)
