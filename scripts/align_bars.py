import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

def apply_alignment():
    html_path = os.path.join("frontend", "index.html")

    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Update .chrome CSS to enforce absolute dead-center positioning for .chrome-center
    old_chrome_center = """.chrome-center {

    flex: 0 1 auto;

    display: flex;

    align-items: center;

    justify-content: center;

    gap: 8px;

    min-width: 0;

  }"""
    
    # Try flexible matching
    if ".chrome-center {" in html:
        idx = html.find(".chrome-center {")
        end_idx = html.find("}", idx)
        old_block = html[idx:end_idx+1]
        new_block = """.chrome-center {
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    pointer-events: auto;
    z-index: 120;
  }"""
        html = html[:idx] + new_block + html[end_idx+1:]
        print("✓ .chrome-center CSS updated to absolute 50% dead-center.")

    # 2. Update .info CSS margin to give 84px clearance above the bottom dock bar
    if ".info {" in html:
        idx = html.find(".info {")
        end_idx = html.find("}", idx)
        info_block = html[idx:end_idx+1]
        
        # Replace margin: 0 auto 16px auto; with margin: 0 auto 84px auto;
        if "margin: 0 auto 16px auto;" in info_block:
            info_block_new = info_block.replace("margin: 0 auto 16px auto;", "margin: 0 auto 84px auto; padding: 18px 22px;")
            html = html[:idx] + info_block_new + html[end_idx+1:]
            print("✓ .info CSS margin-bottom updated to 84px for zero overlap with dock bar.")

    # 3. Update .stage and .orb-container sizing to optimize vertical balance
    if ".stage {" in html:
        idx = html.find(".stage {")
        end_idx = html.find("}", idx)
        stage_block = html[idx:end_idx+1]
        if "gap: 20px;" in stage_block:
            stage_block_new = stage_block.replace("gap: 20px;", "gap: 10px;").replace("padding: 24px 16px;", "padding: 12px 16px 2px 16px;")
            html = html[:idx] + stage_block_new + html[end_idx+1:]
            print("✓ .stage gap and padding tightened for single-screen HUD elegance.")

    # 4. Update .orb-container height and width
    if ".orb-container {" in html:
        idx = html.find(".orb-container {")
        end_idx = html.find("}", idx)
        orb_block = html[idx:end_idx+1]
        if "width: 320px;" in orb_block and "height: 320px;" in orb_block:
            orb_block_new = orb_block.replace("width: 320px;", "width: 270px;").replace("height: 320px;", "height: 270px;")
            html = html[:idx] + orb_block_new + html[end_idx+1:]
            print("✓ .orb-container scaled to 270px x 270px.")

    # 5. Move Wake Word and Biometric Cam buttons from .chrome-right into .chrome-center
    # This creates perfect 3-way balance:
    # Left: Brand + Sliders (~340px)
    # Center: Engine + Comms + Wake + Master (~460px, dead-center above Arc Reactor and Dock Bar!)
    # Right: Vision + Emotion + Agents + Online (~350px)
    wake_btn_str = '<button id="toggle-wake-word"'
    bio_btn_str = '<button id="toggle-biometric-cam"'
    vision_btn_str = '<button id="toggle-vision-stream"'

    if wake_btn_str in html and bio_btn_str in html and vision_btn_str in html:
        # Find the chrome-center closing </div>
        center_start = html.find('<div class="chrome-center">')
        if center_start != -1:
            center_end = html.find('</div>\n\n    <!-- Zone 3:', center_start)
            if center_end == -1:
                center_end = html.find('</div>\r\n\r\n    <!-- Zone 3:', center_start)
            if center_end == -1:
                # search for next <!-- Zone 3
                z3 = html.find('<!-- Zone 3:', center_start)
                center_end = html.rfind('</div>', center_start, z3)

            # Find the buttons in chrome-right
            wake_idx = html.find(wake_btn_str)
            vision_idx = html.find(vision_btn_str)
            
            # The buttons to move are between wake_idx and vision_idx
            btn_snippet = html[wake_idx:vision_idx].strip()
            
            # Remove snippet from chrome-right
            html = html[:wake_idx] + html[vision_idx:]
            
            # Re-find center_end in modified html
            z3_new = html.find('<!-- Zone 3:')
            center_end_new = html.rfind('</div>', 0, z3_new)
            
            # Insert btn_snippet into chrome-center before center_end_new
            insert_content = "\n\n      " + btn_snippet + "\n    "
            html = html[:center_end_new] + insert_content + html[center_end_new:]
            print("✓ Moved Wake Word and Biometric buttons into .chrome-center for perfect symmetry.")

    # Write updated index.html
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("✓ frontend/index.html updated successfully with aligned top and bottom bars.")

if __name__ == "__main__":
    apply_alignment()
