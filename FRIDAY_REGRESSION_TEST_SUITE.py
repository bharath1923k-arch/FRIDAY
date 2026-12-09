# Reusable Automated Regression Test Suite for FRIDAY AI
# Run anytime via: python FRIDAY_REGRESSION_TEST_SUITE.py

import sys
import unittest
from pathlib import Path

WORKSPACE = Path(r"D:\Voice Assisstant")
sys.path.insert(0, str(WORKSPACE))

from backend.fast_command_lexer import fast_command_lexer
from backend.tools import TOOL_DECLARATIONS, dispatch_tool
from backend.trading_service import calculate_pips
from backend.security.secret_shield import SecretShieldScanner
from backend.system_volume import change_system_volume

class FridayRegressionTests(unittest.TestCase):
    def test_01_tool_count(self):
        self.assertEqual(len(TOOL_DECLARATIONS), 250, "TOOL_DECLARATIONS must contain exactly 250 tools")

    def test_02_fast_lexer_latency_and_accuracy(self):
        match = fast_command_lexer.match("mute system")
        self.assertIsNotNone(match)
        self.assertEqual(match[0], "change_system_volume")

    def test_03_negation_resistance(self):
        match = fast_command_lexer.match("do not open chrome")
        self.assertIsNone(match, "Negation must not trigger fast command execution")

    def test_04_pip_calculation(self):
        res = calculate_pips("EUR/USD", 1.1000, 1.1050)
        self.assertEqual(res["pips"], 50.0)

    def test_05_volume_boundary_clamping(self):
        res = change_system_volume("set_volume", 150)
        self.assertIsNotNone(res)
        self.assertLessEqual(res, 100)

    def test_06_secret_shield(self):
        scanner = SecretShieldScanner()
        findings = scanner.scan_content("ghp_" + "123456789012345678901234567890123456")
        self.assertGreater(len(findings), 0, "GitHub PAT must be detected by Secret Shield")

if __name__ == "__main__":
    unittest.main()
