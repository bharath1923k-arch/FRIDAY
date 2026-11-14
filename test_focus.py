"""Test Chrome_WidgetWin_1 class window finding and popping to top."""
import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32

hwnds = []
hwnd = user32.FindWindowExW(None, None, "Chrome_WidgetWin_1", None)
while hwnd:
    hwnds.append(hwnd)
    hwnd = user32.FindWindowExW(None, hwnd, "Chrome_WidgetWin_1", None)

print(f"Found {len(hwnds)} Chrome/Edge 'Chrome_WidgetWin_1' windows:")
for h in hwnds:
    length = user32.GetWindowTextLengthW(h)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(h, buf, length + 1)
    print(f"  [HWND {h}] Title: '{buf.value}'")
