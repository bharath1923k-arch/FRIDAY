"""Friday AI Assistant — Next-Level Floating Desktop HUD Overlay.

Always-on-top, borderless glassmorphic desktop widget with animated hologram orb,
drag-and-drop positioning, live status transcript bar, and instant hotkey integration.
"""
import os
import sys
import time
import math
import threading
import urllib.request
import json
import webbrowser
import tkinter as tk

class FridayHUDOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Friday AI Desktop HUD")
        
        # Configure borderless, topmost, transparent background
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", "black")
        self.root.configure(bg="black")
        
        # Widget Dimensions
        self.width = 400
        self.height = 110
        
        # Position in bottom-right corner above taskbar
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()
        self.target_x = self.screen_width - self.width - 25
        self.target_y = self.screen_height - self.height - 65
        
        self.current_y = self.screen_height
        self.root.geometry(f"{self.width}x{self.height}+{self.target_x}+{self.current_y}")
        
        # Main Canvas
        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height, bg="black", highlightthickness=0)
        self.canvas.pack()
        
        # Glassmorphic Container Border
        self.draw_glass_container()
        
        # Title & Status Text
        self.canvas.create_text(115, 32, text="FRIDAY AI", font=("Consolas", 16, "bold"), fill="#00e5ff", anchor="w")
        self.status_text = self.canvas.create_text(115, 58, text="HUD Active | Tap 🎙 to speak", font=("Consolas", 9), fill="#88ffff", anchor="w", width=230)
        
        # Interactive Action Buttons
        self.mic_btn = self.canvas.create_text(320, 32, text="🎙️ TALK", font=("Consolas", 10, "bold"), fill="#00e5ff", activefill="#ffffff")
        self.canvas.tag_bind(self.mic_btn, "<Button-1>", self.on_mic_click)
        
        self.dash_btn = self.canvas.create_text(320, 58, text="🌐 WEB", font=("Consolas", 10, "bold"), fill="#ff9900", activefill="#ffffff")
        self.canvas.tag_bind(self.dash_btn, "<Button-1>", self.on_dashboard_click)
        
        # Close Button
        self.close_btn = self.canvas.create_text(self.width - 20, 22, text="✕", font=("Consolas", 11, "bold"), fill="#ff3366", activefill="#ff99bb")
        self.canvas.tag_bind(self.close_btn, "<Button-1>", self.close_overlay)
        
        # Drag State
        self.drag_x = 0
        self.drag_y = 0
        self.canvas.bind("<Button-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag_motion)
        self.canvas.bind("<Double-Button-1>", self.on_dashboard_click)
        
        # Animation State
        self.pulse_val = 0.0
        self.rotation = 0.0
        self.anim_step = 0  # 0=slide-in, 1=active pulse
        self.orb_center_x = 55
        self.orb_center_y = 55
        self.orb_elements = []
        
        self.state = "idle"  # idle | listening | thinking | speaking
        
        self.update_orb(26)
        self.slide_in()
        self.animate_loop()
        
        # Poll backend status thread
        threading.Thread(target=self.poll_backend_status, daemon=True).start()

    def draw_glass_container(self):
        x1, y1, x2, y2 = 8, 8, self.width - 8, self.height - 8
        radius = 18
        points = [
            x1 + radius, y1, x1 + radius, y1, x2 - radius, y1, x2 - radius, y1,
            x2, y1, x2, y1 + radius, x2, y1 + radius, x2, y2 - radius,
            x2, y2 - radius, x2, y2, x2 - radius, y2, x2 - radius, y2,
            x1 + radius, y2, x1 + radius, y2, x1, y2, x1, y2 - radius,
            x1, y2 - radius, x1, y1 + radius, x1, y1 + radius, x1, y1
        ]
        self.container = self.canvas.create_polygon(points, fill="#0a0f1d", outline="#00e5ff", width=2, smooth=True)

    def draw_spider_mask(self, cx, cy, r):
        # Cyan Glowing Orb Core
        color_map = {
            "idle": "#00e5ff",
            "listening": "#00ffcc",
            "thinking": "#ffaa00",
            "speaking": "#ff0055"
        }
        fill_color = color_map.get(self.state, "#00e5ff")
        elem = self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill_color, outline="#ffffff", width=2)
        self.orb_elements.append(elem)
        
        # Spider Suit Eye Vectors
        eye_scale = r / 30.0
        left_eye = [cx - 18 * eye_scale, cy - 2 * eye_scale, cx - 8 * eye_scale, cy - 12 * eye_scale, cx - 2 * eye_scale, cy - 3 * eye_scale, cx - 9 * eye_scale, cy + 7 * eye_scale]
        elem = self.canvas.create_polygon(left_eye, fill="#ffffff", outline="#050814", width=2, smooth=True)
        self.orb_elements.append(elem)
        
        right_eye = [cx + 18 * eye_scale, cy - 2 * eye_scale, cx + 8 * eye_scale, cy - 12 * eye_scale, cx + 2 * eye_scale, cy - 3 * eye_scale, cx + 9 * eye_scale, cy + 7 * eye_scale]
        elem = self.canvas.create_polygon(right_eye, fill="#ffffff", outline="#050814", width=2, smooth=True)
        self.orb_elements.append(elem)

    def update_orb(self, base_r):
        for elem in self.orb_elements:
            self.canvas.delete(elem)
        self.orb_elements.clear()
        
        cx, cy = self.orb_center_x, self.orb_center_y
        rot = self.rotation
        
        # 1. Central Spider Core
        self.draw_spider_mask(cx, cy, base_r * 0.9)
        
        # 2. Inner Ring with orbiting particle
        r1 = base_r * 1.25
        ring1_color = "#ff0055" if self.state == "speaking" else "#00e5ff"
        elem = self.canvas.create_oval(cx - r1, cy - r1, cx + r1, cy + r1, outline=ring1_color, width=1)
        self.orb_elements.append(elem)
        
        p1_x = cx + r1 * math.cos(rot * 2)
        p1_y = cy + r1 * math.sin(rot * 2)
        elem = self.canvas.create_oval(p1_x - 3, p1_y - 3, p1_x + 3, p1_y + 3, fill=ring1_color, outline="")
        self.orb_elements.append(elem)
        
        # 3. Outer Dashed Arc
        r2 = base_r * 1.55
        arc_angle = math.degrees(rot) % 360
        elem = self.canvas.create_arc(cx - r2, cy - r2, cx + r2, cy + r2, start=arc_angle, extent=110, outline="#ffaa00" if self.state == "thinking" else "#0088cc", style=tk.ARC, width=2)
        self.orb_elements.append(elem)

    def start_drag(self, event):
        self.drag_x = event.x
        self.drag_y = event.y

    def drag_motion(self, event):
        dx = event.x - self.drag_x
        dy = event.y - self.drag_y
        x = self.root.winfo_x() + dx
        y = self.root.winfo_y() + dy
        self.root.geometry(f"+{x}+{y}")

    def on_mic_click(self, event):
        webbrowser.open("http://127.0.0.1:8000")
        return "break"

    def on_dashboard_click(self, event):
        webbrowser.open("http://127.0.0.1:8000")
        return "break"

    def close_overlay(self, event):
        self.root.destroy()
        return "break"

    def slide_in(self):
        if self.anim_step == 0:
            step = (self.current_y - self.target_y) / 7.0
            if step < 1.0:
                self.current_y = self.target_y
                self.anim_step = 1
            else:
                self.current_y -= max(1, int(step))
            self.root.geometry(f"{self.width}x{self.height}+{self.target_x}+{int(self.current_y)}")
            self.root.after(15, self.slide_in)

    def animate_loop(self):
        if self.anim_step == 1:
            self.pulse_val += 0.08
            self.rotation += 0.04
            radius = 22 + 3.5 * math.sin(self.pulse_val)
            self.update_orb(radius)
        self.root.after(35, self.animate_loop)

    def poll_backend_status(self):
        while True:
            try:
                req = urllib.request.urlopen("http://127.0.0.1:8000/api/spider-sense/status", timeout=2)
                data = json.loads(req.read().decode("utf-8"))
                if data:
                    c_cpu = data.get("cpu_percent", 0)
                    c_ram = data.get("ram_percent", 0)
                    self.canvas.itemconfig(self.status_text, text=f"CPU: {c_cpu}% | RAM: {c_ram}% | Friday Active")
            except Exception:
                pass
            time.sleep(3)

    def run(self):
        self.root.mainloop()

def launch_friday_overlay():
    overlay = FridayHUDOverlay()
    overlay.run()

if __name__ == "__main__":
    launch_friday_overlay()
