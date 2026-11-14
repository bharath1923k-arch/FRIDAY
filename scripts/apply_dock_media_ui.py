import os
import sys
sys.stdout.reconfigure(encoding='utf-8')

def apply_updates():
    html_path = os.path.join("frontend", "index.html")
    js_path = os.path.join("frontend", "main.js")

    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    # Detect line endings
    crlf = "\r\n" if "\r\n" in html else "\n"

    # =========================================================================
    # 1. CSS INSERTION (Before </style>)
    # =========================================================================
    css_to_add = """
  /* =========================================================================
     SPIDER-COMMAND DOCK BAR: UNIFIED LAUNCHER & CREATIVE MEDIA STUDIO
     ========================================================================= */
  .spider-dock-bar {
    position: fixed;
    bottom: 16px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 9999;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 7px 14px;
    background: rgba(10, 14, 26, 0.94);
    border: 1px solid rgba(0, 229, 255, 0.4);
    border-radius: 24px;
    backdrop-filter: blur(24px);
    box-shadow: 0 14px 44px rgba(0, 0, 0, 0.85), 0 0 24px rgba(0, 229, 255, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
    max-width: 96vw;
    overflow-x: auto;
    scrollbar-width: none;
  }
  .spider-dock-bar::-webkit-scrollbar {
    display: none;
  }
  .spider-dock-bar:hover {
    border-color: rgba(0, 229, 255, 0.7);
    box-shadow: 0 18px 55px rgba(0, 0, 0, 0.95), 0 0 36px rgba(0, 229, 255, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.2);
  }
  .dock-cluster {
    display: flex;
    align-items: center;
    gap: 7px;
  }
  .dock-cluster-media {
    background: rgba(255, 255, 255, 0.03);
    padding: 2px 5px;
    border-radius: 16px;
    border: 1px dashed rgba(236, 72, 153, 0.35);
  }
  .dock-btn {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #F0F4FF;
    cursor: pointer;
    font-size: 19px;
    transition: all 0.22s cubic-bezier(0.34, 1.56, 0.64, 1);
    user-select: none;
    flex-shrink: 0;
  }
  .dock-btn:hover {
    transform: translateY(-6px) scale(1.16);
    background: rgba(0, 229, 255, 0.18);
    border-color: var(--spidey-cyan, #00E5FF);
    box-shadow: 0 8px 24px rgba(0, 229, 255, 0.45);
    z-index: 10;
  }
  .dock-btn:active {
    transform: translateY(-2px) scale(1.05);
  }
  .dock-btn-image {
    background: linear-gradient(135deg, rgba(236, 72, 153, 0.2), rgba(168, 85, 247, 0.25));
    border-color: rgba(236, 72, 153, 0.5);
  }
  .dock-btn-image:hover {
    background: linear-gradient(135deg, rgba(236, 72, 153, 0.4), rgba(168, 85, 247, 0.5));
    border-color: #EC4899;
    box-shadow: 0 8px 25px rgba(236, 72, 153, 0.6);
  }
  .dock-btn-video {
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.2), rgba(0, 229, 255, 0.25));
    border-color: rgba(0, 229, 255, 0.5);
  }
  .dock-btn-video:hover {
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.4), rgba(0, 229, 255, 0.5));
    border-color: #00E5FF;
    box-shadow: 0 8px 25px rgba(0, 229, 255, 0.6);
  }
  .dock-btn-gallery {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(0, 229, 255, 0.15));
    border-color: rgba(16, 185, 129, 0.4);
  }
  .dock-btn-gallery:hover {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.35), rgba(0, 229, 255, 0.35));
    border-color: #10B981;
    box-shadow: 0 8px 25px rgba(16, 185, 129, 0.5);
  }
  .dock-badge {
    position: absolute;
    top: -4px;
    right: -4px;
    font-family: var(--font-ui, 'Rajdhani', sans-serif);
    font-size: 8px;
    font-weight: 900;
    padding: 1px 4px;
    border-radius: 4px;
    letter-spacing: 0.05em;
  }
  .dock-btn-image .dock-badge {
    background: #EC4899;
    color: #FFF;
    box-shadow: 0 0 6px #EC4899;
  }
  .dock-btn-video .dock-badge {
    background: #00E5FF;
    color: #000;
    box-shadow: 0 0 6px #00E5FF;
  }
  .dock-tooltip {
    position: absolute;
    bottom: calc(100% + 12px);
    left: 50%;
    transform: translateX(-50%) translateY(4px);
    background: rgba(8, 12, 22, 0.96);
    border: 1px solid rgba(0, 229, 255, 0.45);
    border-radius: 6px;
    padding: 5px 9px;
    font-family: var(--font-ui, 'Rajdhani', sans-serif);
    font-size: 11px;
    font-weight: 700;
    color: #FFF;
    letter-spacing: 0.08em;
    white-space: nowrap;
    pointer-events: none;
    opacity: 0;
    transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.85);
    z-index: 100;
  }
  .dock-btn:hover .dock-tooltip {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
  .dock-divider {
    width: 1px;
    height: 30px;
    background: linear-gradient(180deg, transparent, rgba(0, 229, 255, 0.5), transparent);
    margin: 0 3px;
    flex-shrink: 0;
  }

  /* MEDIA STUDIO DRAWER STYLES */
  .media-studio-drawer {
    width: 540px !important;
    max-width: 95vw !important;
    border-color: rgba(236, 72, 153, 0.45) !important;
    box-shadow: 0 15px 50px rgba(0, 0, 0, 0.95), 0 0 35px rgba(236, 72, 153, 0.25) !important;
  }
  .media-tab-pane {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .media-engine-badge-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: rgba(14, 18, 30, 0.9);
    border: 1px solid rgba(236, 72, 153, 0.3);
    border-radius: 8px;
    padding: 8px 12px;
    margin-bottom: 4px;
  }
  .media-engine-info {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .media-engine-dot {
    color: #EC4899;
    font-size: 10px;
    text-shadow: 0 0 8px #EC4899;
  }
  .media-engine-name {
    font-family: var(--font-ui);
    font-size: 12px;
    font-weight: 800;
    color: #FFF;
    letter-spacing: 0.08em;
  }
  .media-engine-meta {
    font-size: 11px;
    color: rgba(255, 255, 255, 0.5);
  }
  .media-cost-tag {
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 800;
    color: #34D399;
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(16, 185, 129, 0.4);
    padding: 2px 7px;
    border-radius: 4px;
    letter-spacing: 0.06em;
  }
  .media-section-label {
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 800;
    color: var(--spidey-cyan, #00E5FF);
    letter-spacing: 0.12em;
    margin-top: 4px;
  }
  .media-prompt-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .media-chip {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: rgba(240, 244, 255, 0.85);
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.18s ease;
  }
  .media-chip:hover {
    background: rgba(236, 72, 153, 0.2);
    border-color: #EC4899;
    color: #FFF;
  }
  .media-prompt-textarea {
    width: 100%;
    background: rgba(8, 12, 22, 0.85);
    border: 1px solid rgba(0, 229, 255, 0.35);
    border-radius: 8px;
    padding: 10px 12px;
    color: #FFF;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    font-size: 13px;
    line-height: 1.5;
    resize: vertical;
    outline: none;
    transition: border-color 0.2s ease;
    box-sizing: border-box;
  }
  .media-prompt-textarea:focus {
    border-color: #EC4899;
    box-shadow: 0 0 14px rgba(236, 72, 153, 0.3);
  }
  .media-pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .media-pill-btn {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: rgba(240, 244, 255, 0.75);
    padding: 5px 10px;
    border-radius: 6px;
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.18s ease;
  }
  .media-pill-btn:hover {
    background: rgba(255, 255, 255, 0.12);
    color: #FFF;
  }
  .media-pill-btn.active {
    background: rgba(236, 72, 153, 0.25);
    border-color: #EC4899;
    color: #FFF;
    box-shadow: 0 0 10px rgba(236, 72, 153, 0.4);
  }
  #video-motion-pills .media-pill-btn.active,
  #video-specs-pills .media-pill-btn.active {
    background: rgba(0, 229, 255, 0.25);
    border-color: #00E5FF;
    color: #FFF;
    box-shadow: 0 0 10px rgba(0, 229, 255, 0.4);
  }
  .media-primary-btn {
    width: 100%;
    padding: 12px;
    border-radius: 8px;
    border: none;
    color: #FFF;
    font-family: var(--font-ui);
    font-size: 13px;
    font-weight: 900;
    letter-spacing: 0.1em;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    transition: all 0.22s ease;
  }
  .media-primary-btn:hover {
    filter: brightness(1.15);
    transform: translateY(-1px);
  }
  .media-status-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    background: rgba(14, 18, 30, 0.85);
    border: 1px solid rgba(0, 229, 255, 0.35);
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
    color: var(--spidey-cyan);
    font-weight: 600;
  }
  .media-status-pulse {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #EC4899;
    box-shadow: 0 0 8px #EC4899;
    animation: statusPulse 1.2s infinite ease-in-out;
  }
  @keyframes statusPulse {
    0%, 100% { opacity: 0.4; transform: scale(0.9); }
    50% { opacity: 1; transform: scale(1.2); }
  }
  .media-output-card {
    background: rgba(8, 12, 22, 0.95);
    border: 1px solid rgba(236, 72, 153, 0.4);
    border-radius: 10px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.7);
  }
  .media-card-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 800;
  }
  .media-card-tag {
    color: #F472B6;
    letter-spacing: 0.08em;
  }
  .media-card-meta {
    color: rgba(255, 255, 255, 0.5);
    font-size: 10px;
  }
  .media-img-container, .media-vid-container {
    width: 100%;
    max-height: 380px;
    overflow: hidden;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: #000;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .media-img-container img {
    width: 100%;
    height: auto;
    object-fit: contain;
    display: block;
    cursor: zoom-in;
  }
  .media-vid-container video {
    width: 100%;
    height: auto;
    max-height: 340px;
    display: block;
  }
  .media-card-actions {
    display: flex;
    gap: 8px;
    margin-top: 4px;
  }
  .media-action-btn {
    flex: 1;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #FFF;
    border-radius: 6px;
    padding: 8px 10px;
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    text-align: center;
    text-decoration: none;
    transition: all 0.18s ease;
  }
  .media-action-btn:hover {
    background: rgba(255, 255, 255, 0.15);
    border-color: #FFF;
  }
  .media-download-btn {
    background: rgba(236, 72, 153, 0.2);
    border-color: #EC4899;
    color: #F472B6;
  }
  .media-download-btn:hover {
    background: rgba(236, 72, 153, 0.4);
    color: #FFF;
  }
  .media-filter-row {
    display: flex;
    gap: 6px;
  }
  .media-filter-btn {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: rgba(255, 255, 255, 0.7);
    padding: 4px 8px;
    border-radius: 6px;
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
  }
  .media-filter-btn.active {
    background: rgba(0, 229, 255, 0.2);
    border-color: #00E5FF;
    color: #FFF;
  }
  .media-refresh-btn {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: rgba(255, 255, 255, 0.8);
    padding: 4px 10px;
    border-radius: 6px;
    font-family: var(--font-ui);
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
  }
  .media-refresh-btn:hover {
    background: rgba(255, 255, 255, 0.15);
    color: #FFF;
  }
  .gallery-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 12px;
    max-height: calc(100vh - 220px);
    overflow-y: auto;
    padding-right: 4px;
  }
  .gallery-item-card {
    background: rgba(14, 18, 30, 0.9);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    transition: all 0.2s ease;
  }
  .gallery-item-card:hover {
    border-color: rgba(0, 229, 255, 0.5);
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.7);
  }
  .gallery-thumb-wrap {
    width: 100%;
    height: 140px;
    background: #000;
    position: relative;
    overflow: hidden;
  }
  .gallery-thumb-wrap img, .gallery-thumb-wrap video {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
  .gallery-item-badge {
    position: absolute;
    top: 6px;
    left: 6px;
    font-family: var(--font-ui);
    font-size: 9px;
    font-weight: 800;
    padding: 2px 6px;
    border-radius: 4px;
    background: rgba(0, 0, 0, 0.75);
    color: #FFF;
    border: 1px solid rgba(255, 255, 255, 0.2);
  }
  .gallery-item-info {
    padding: 8px 10px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .gallery-item-name {
    font-size: 11px;
    font-weight: 700;
    color: #FFF;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .gallery-item-meta {
    font-size: 10px;
    color: rgba(255, 255, 255, 0.45);
    display: flex;
    justify-content: space-between;
  }
  .gallery-item-btn-row {
    display: flex;
    gap: 6px;
    margin-top: 6px;
  }
  .gallery-card-btn {
    flex: 1;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #FFF;
    border-radius: 4px;
    padding: 4px 6px;
    font-size: 10px;
    font-weight: 700;
    text-align: center;
    text-decoration: none;
    cursor: pointer;
  }
  .gallery-card-btn:hover {
    background: rgba(0, 229, 255, 0.25);
    border-color: #00E5FF;
  }
  .btn-spinner {
    width: 14px;
    height: 14px;
    border: 2px solid rgba(255, 255, 255, 0.3);
    border-top-color: #FFF;
    border-radius: 50%;
    animation: btnSpin 0.7s linear infinite;
    display: inline-block;
  }
  @keyframes btnSpin {
    to { transform: rotate(360deg); }
  }

  @media (max-width: 768px) {
    .spider-dock-bar {
      bottom: 8px;
      padding: 5px 8px;
      border-radius: 18px;
    }
    .dock-btn {
      width: 38px;
      height: 38px;
      font-size: 16px;
    }
  }
"""

    if ".spider-dock-bar {" not in html:
        # Add to drawer open selector list
        old_drawer_line = ".github-drawer.open, .rag-drawer.open, .scratchpad-drawer.open, .code-drawer.open, .linkedin-drawer.open, .healing-drawer.open, .mobile-drawer.open {"
        new_drawer_line = ".github-drawer.open, .rag-drawer.open, .scratchpad-drawer.open, .code-drawer.open, .linkedin-drawer.open, .healing-drawer.open, .mobile-drawer.open, .media-studio-drawer.open {"
        if old_drawer_line in html:
            html = html.replace(old_drawer_line, new_drawer_line, 1)

        style_end = html.rfind("</style>")
        if style_end != -1:
            html = html[:style_end] + css_to_add + html[style_end:]
            print("✓ CSS rules added successfully.")

    # =========================================================================
    # 2. TOP NAV AGENTS DROPDOWN ITEMS
    # =========================================================================
    agents_items = """
            <button type="button" class="agents-menu-item" id="menu-item-image-studio" style="background: linear-gradient(135deg, rgba(236, 72, 153, 0.15), rgba(168, 85, 247, 0.12)); border: 1px solid rgba(236, 72, 153, 0.45); margin-bottom: 4px;" title="FLUX.1 Schnell AI Image Creation Agent">
              <span class="menu-icon" style="background: rgba(236, 72, 153, 0.25); border: 1px solid #EC4899; color: #F472B6;">🎨</span>
              <div class="menu-text">
                <div class="menu-title" style="display: flex; justify-content: space-between; align-items: center;">
                  <span style="color: #F472B6; font-weight: 700;">FLUX.1 Image Studio</span>
                  <span style="font-size: 11px; color: #F472B6; font-weight: 700;">● READY</span>
                </div>
                <div class="menu-desc">High-Precision 8K Diffusion Art</div>
              </div>
              <span class="menu-shortcut" style="color: #F472B6; border-color: rgba(236, 72, 153, 0.4);">IMAGE</span>
            </button>

            <button type="button" class="agents-menu-item" id="menu-item-video-studio" style="background: linear-gradient(135deg, rgba(59, 130, 246, 0.15), rgba(0, 229, 255, 0.12)); border: 1px solid rgba(0, 229, 255, 0.45); margin-bottom: 8px;" title="LTX-Video AI Video Creation Agent">
              <span class="menu-icon" style="background: rgba(0, 229, 255, 0.25); border: 1px solid #00E5FF; color: #00E5FF;">🎬</span>
              <div class="menu-text">
                <div class="menu-title" style="display: flex; justify-content: space-between; align-items: center;">
                  <span style="color: #00E5FF; font-weight: 700;">LTX-Video Studio</span>
                  <span style="font-size: 11px; color: #00E5FF; font-weight: 700;">● READY</span>
                </div>
                <div class="menu-desc">24 FPS Motion Video Synthesizer</div>
              </div>
              <span class="menu-shortcut" style="color: #00E5FF; border-color: rgba(0, 229, 255, 0.4);">VIDEO</span>
            </button>
"""
    if "menu-item-image-studio" not in html:
        # Update badge
        html = html.replace('12 AGENTS', '14 AGENTS', 1)
        swarm_anchor = 'id="menu-item-swarm-hub"'
        idx = html.find(swarm_anchor)
        if idx != -1:
            btn_start = html.rfind('<button', 0, idx)
            html = html[:btn_start] + agents_items + html[btn_start:]
            print("✓ Top-nav AGENTS dropdown items inserted.")

    # =========================================================================
    # 3. COMPOSER POPUP MENU ROWS
    # =========================================================================
    composer_media_rows = """
          <!-- 7. FLUX.1 Image Studio -->
          <button type="button" class="composer-menu-row" data-key="image-studio" id="menu-create-image">
            <span class="composer-menu-icon" style="background: rgba(236, 72, 153, 0.2); border-radius: 4px; padding: 2px;">🎨</span>
            <span class="composer-menu-name">Create Image (FLUX.1)</span>
            <span class="composer-menu-desc">Generate 8K photorealistic art</span>
            <span class="composer-menu-badge" style="background: rgba(236, 72, 153, 0.2); color: #F472B6;">FLUX.1</span>
          </button>

          <!-- 8. LTX-Video Studio -->
          <button type="button" class="composer-menu-row" data-key="video-studio" id="menu-create-video">
            <span class="composer-menu-icon" style="background: rgba(0, 229, 255, 0.2); border-radius: 4px; padding: 2px;">🎬</span>
            <span class="composer-menu-name">Create Video (LTX-Video)</span>
            <span class="composer-menu-desc">Synthesize 24 FPS MP4 motion clips</span>
            <span class="composer-menu-badge" style="background: rgba(0, 229, 255, 0.2); color: #00E5FF;">LTX</span>
          </button>
"""
    if "menu-create-image" not in html:
        footer_anchor = 'id="composer-menu-footer"'
        idx = html.find(footer_anchor)
        if idx != -1:
            div_end = html.rfind('</div>', 0, idx)
            html = html[:div_end] + composer_media_rows + html[div_end:]
            print("✓ Composer popover menu rows inserted.")

    # =========================================================================
    # 4. SPIDER DOCK BAR & CREATIVE MEDIA STUDIO DRAWER (Before biometric video)
    # =========================================================================
    dock_and_drawer_html = """
  <!-- ========================================================================= -->
  <!-- SPIDER-COMMAND DOCK BAR: UNIFIED LAUNCHER & CREATIVE MEDIA STUDIO CLUSTER -->
  <!-- ========================================================================= -->
  <nav id="spider-dock-bar" class="spider-dock-bar" aria-label="Spider-Suit Command Dock">
    <div class="dock-cluster dock-cluster-media">
      <!-- 1. FLUX.1 Image Studio -->
      <button type="button" id="dock-btn-image" class="dock-btn dock-btn-image" title="FLUX.1 Image Studio (Ctrl+Shift+I)" aria-label="Image Studio">
        <span class="dock-icon">🎨</span>
        <span class="dock-badge">IMG</span>
        <span class="dock-tooltip">🎨 Image Studio (FLUX.1)</span>
      </button>

      <!-- 2. LTX-Video Studio -->
      <button type="button" id="dock-btn-video" class="dock-btn dock-btn-video" title="LTX-Video Studio (Ctrl+Shift+V)" aria-label="Video Studio">
        <span class="dock-icon">🎬</span>
        <span class="dock-badge">VID</span>
        <span class="dock-tooltip">🎬 Video Studio (LTX)</span>
      </button>

      <!-- 3. Media Vault & Gallery -->
      <button type="button" id="dock-btn-gallery" class="dock-btn dock-btn-gallery" title="Media Gallery (Ctrl+Shift+G)" aria-label="Media Gallery">
        <span class="dock-icon">🖼️</span>
        <span class="dock-tooltip">🖼️ Media Gallery</span>
      </button>
    </div>

    <div class="dock-divider"></div>

    <div class="dock-cluster dock-cluster-agents">
      <!-- 4. Multi-Agent Swarm Deck -->
      <button type="button" id="dock-btn-swarm" class="dock-btn" title="Multi-Agent Swarm Deck" aria-label="Swarm Deck">
        <span class="dock-icon">⚡</span>
        <span class="dock-tooltip">⚡ Swarm Deck</span>
      </button>

      <!-- 5. LeetCode & Code Intelligence -->
      <button type="button" id="dock-btn-code" class="dock-btn" title="LeetCode Solver Pro" aria-label="LeetCode Solver">
        <span class="dock-icon">🧩</span>
        <span class="dock-tooltip">🧩 LeetCode Pro</span>
      </button>

      <!-- 6. LinkedIn Studio -->
      <button type="button" id="dock-btn-linkedin" class="dock-btn" title="LinkedIn Studio" aria-label="LinkedIn Studio">
        <span class="dock-icon">💼</span>
        <span class="dock-tooltip">💼 LinkedIn Studio</span>
      </button>

      <!-- 7. Quant Trading MT5 -->
      <button type="button" id="dock-btn-trading" class="dock-btn" title="Quant Trading View" aria-label="Trading Floor">
        <span class="dock-icon">📈</span>
        <span class="dock-tooltip">📈 Quant Trading</span>
      </button>

      <!-- 8. Knowledge Vault RAG -->
      <button type="button" id="dock-btn-rag" class="dock-btn" title="Knowledge Vault & RAG" aria-label="Knowledge Vault">
        <span class="dock-icon">🧠</span>
        <span class="dock-tooltip">🧠 Knowledge Vault</span>
      </button>

      <!-- 9. Scratchpad Notes -->
      <button type="button" id="dock-btn-scratchpad" class="dock-btn" title="Scratchpad Notes" aria-label="Scratchpad">
        <span class="dock-icon">📝</span>
        <span class="dock-tooltip">📝 Scratchpad</span>
      </button>

      <!-- 10. Screen Vision -->
      <button type="button" id="dock-btn-vision" class="dock-btn" title="Screen Vision OCR & Analysis" aria-label="Screen Vision">
        <span class="dock-icon">👁️</span>
        <span class="dock-tooltip">👁️ Screen Vision</span>
      </button>

      <!-- 11. Voice Comms Toggle -->
      <button type="button" id="dock-btn-voice" class="dock-btn" title="Toggle Live Voice Comms" aria-label="Voice Comms">
        <span class="dock-icon">🎙️</span>
        <span class="dock-tooltip">🎙️ Voice Comms</span>
      </button>
    </div>
  </nav>

  <!-- ========================================================================= -->
  <!-- CREATIVE MEDIA STUDIO DRAWER (FLUX.1 SCHNELL & LTX-VIDEO & MEDIA GALLERY) -->
  <!-- ========================================================================= -->
  <div id="media-studio-drawer" class="github-drawer media-studio-drawer">
    <div class="code-drawer-header" style="border-bottom: 1px solid rgba(236, 72, 153, 0.3); padding-bottom: 14px; margin-bottom: 12px;">
      <div class="code-drawer-title" style="display: flex; align-items: center; gap: 8px;">
        <span style="font-size: 20px;">🎨</span>
        <span style="font-family: var(--font-ui); font-size: 15px; font-weight: 800; color: #FFF; letter-spacing: 0.12em;">CREATIVE MEDIA STUDIO</span>
        <span class="lc-badge-pill" style="background: rgba(236, 72, 153, 0.2); border: 1px solid #EC4899; color: #F472B6; font-size: 10px; font-weight: 800;">FLUX.1 + LTX</span>
      </div>
      <button id="close-media-studio-drawer" class="code-drawer-close" style="background: transparent; border: 1px solid rgba(236, 72, 153, 0.4); color: #F472B6;" title="Close Media Studio (Esc)">✕</button>
    </div>

    <!-- Media Studio Tab Navigation -->
    <div class="lc-tab-bar" style="border-bottom: 1px solid rgba(255, 255, 255, 0.1); margin-bottom: 16px;">
      <button type="button" class="lc-tab-btn active" data-media-tab="tab-image-studio" id="tab-btn-image-studio">🎨 IMAGE CREATOR</button>
      <button type="button" class="lc-tab-btn" data-media-tab="tab-video-studio" id="tab-btn-video-studio">🎬 VIDEO CREATOR</button>
      <button type="button" class="lc-tab-btn" data-media-tab="tab-media-gallery" id="tab-btn-media-gallery">🖼️ MEDIA GALLERY (<span id="gallery-total-count">0</span>)</button>
    </div>

    <!-- TAB 1: FLUX.1 IMAGE STUDIO -->
    <div id="tab-image-studio" class="media-tab-pane active">
      <div class="media-engine-badge-bar">
        <div class="media-engine-info">
          <span class="media-engine-dot">●</span>
          <span class="media-engine-name">ENGINE: FLUX.1 [schnell]</span>
          <span class="media-engine-meta">1024x1024 • 4-Step Distilled</span>
        </div>
        <span class="media-cost-tag">RTX 5060 ZERO-VRAM HYBRID</span>
      </div>

      <!-- Quick Inspiration Chips -->
      <div class="media-section-label">QUICK PROMPT INSPIRATION:</div>
      <div class="media-prompt-chips">
        <button type="button" class="media-chip" data-prompt="Futuristic Spider-Man perched on a Neo-Tokyo skyscraper in pouring rain, cinematic lighting, 8k render">🕸️ Neon Spider-Man</button>
        <button type="button" class="media-chip" data-prompt="Tony Stark holographic arc reactor blueprint glowing bright electric blue with floating telemetry">💡 Arc Reactor Core</button>
        <button type="button" class="media-chip" data-prompt="Cyberpunk Spider-Gwen action pose in neon alleyway, vibrant comic style, dynamic angle">⚡ Cyber Spider-Gwen</button>
        <button type="button" class="media-chip" data-prompt="Ultra-detailed futuristic AI quantum computer motherboard with glowing circuits and fiber optics">🔮 Quantum Server</button>
      </div>

      <!-- Prompt Input -->
      <div class="media-section-label" style="margin-top: 10px;">CREATIVE PROMPT:</div>
      <textarea id="image-prompt-input" class="media-prompt-textarea" rows="3" placeholder="Describe the image you want to generate in detail (e.g. Spider-Man in futuristic nanotech armor glowing blue...)..."></textarea>

      <!-- Style Presets -->
      <div class="media-section-label" style="margin-top: 10px;">ARTISTIC STYLE:</div>
      <div class="media-pill-row" id="image-style-pills">
        <button type="button" class="media-pill-btn active" data-style="photorealistic">Photorealistic</button>
        <button type="button" class="media-pill-btn" data-style="cyberpunk">Cyberpunk</button>
        <button type="button" class="media-pill-btn" data-style="anime">Anime</button>
        <button type="button" class="media-pill-btn" data-style="3d-render">3D Render</button>
        <button type="button" class="media-pill-btn" data-style="cinematic">Cinematic</button>
        <button type="button" class="media-pill-btn" data-style="fantasy">Fantasy</button>
        <button type="button" class="media-pill-btn" data-style="sketch">Sketch</button>
      </div>

      <!-- Aspect Ratio -->
      <div class="media-section-label" style="margin-top: 10px;">ASPECT RATIO:</div>
      <div class="media-pill-row" id="image-ratio-pills">
        <button type="button" class="media-pill-btn active" data-ratio="1:1">1:1 Square</button>
        <button type="button" class="media-pill-btn" data-ratio="16:9">16:9 Landscape</button>
        <button type="button" class="media-pill-btn" data-ratio="9:16">9:16 Story</button>
        <button type="button" class="media-pill-btn" data-ratio="4:3">4:3 Standard</button>
        <button type="button" class="media-pill-btn" data-ratio="21:9">21:9 Ultrawide</button>
      </div>

      <!-- Generate Button -->
      <button type="button" id="btn-generate-image" class="media-primary-btn" style="background: linear-gradient(135deg, #EC4899 0%, #8B5CF6 100%); box-shadow: 0 0 20px rgba(236, 72, 153, 0.45); margin-top: 14px;">
        <span class="btn-spinner" id="image-spinner" style="display: none;"></span>
        <span class="btn-label" id="image-btn-label">🎨 GENERATE FLUX.1 IMAGE</span>
      </button>

      <!-- Image Status & Progress -->
      <div id="image-status-bar" class="media-status-bar" style="display: none;">
        <span class="media-status-pulse"></span>
        <span id="image-status-text">Synthesizing latent diffusion tensors...</span>
      </div>

      <!-- Image Output Box -->
      <div id="image-output-card" class="media-output-card" style="display: none;">
        <div class="media-card-top">
          <span class="media-card-tag">FLUX.1 SCHNELL RENDER</span>
          <span id="image-meta-time" class="media-card-meta">--</span>
        </div>
        <div class="media-img-container">
          <img id="image-output-preview" src="" alt="Generated AI Image" />
        </div>
        <div class="media-card-actions">
          <a id="image-download-link" href="#" download="flux_image.png" class="media-action-btn media-download-btn">⬇️ Download PNG</a>
          <button type="button" id="btn-copy-image-link" class="media-action-btn">📋 Copy URL</button>
          <button type="button" id="btn-fullscreen-image" class="media-action-btn">🔍 Fullscreen</button>
        </div>
      </div>
    </div>

    <!-- TAB 2: LTX-VIDEO STUDIO -->
    <div id="tab-video-studio" class="media-tab-pane" style="display: none;">
      <div class="media-engine-badge-bar">
        <div class="media-engine-info">
          <span class="media-engine-dot" style="background: #00E5FF; box-shadow: 0 0 8px #00E5FF;">●</span>
          <span class="media-engine-name">ENGINE: Lightricks/LTX-Video</span>
          <span class="media-engine-meta">24 FPS • Motion Synthesizer</span>
        </div>
        <span class="media-cost-tag" style="background: rgba(0, 229, 255, 0.15); border-color: rgba(0, 229, 255, 0.4); color: #00E5FF;">CINEMATIC MP4</span>
      </div>

      <!-- Quick Inspiration Chips -->
      <div class="media-section-label">QUICK VIDEO INSPIRATION:</div>
      <div class="media-prompt-chips">
        <button type="button" class="media-chip" data-prompt="Spider-Man swinging between neon illuminated skyscrapers during night lightning storm, cinematic 24fps motion">🕸️ Skyscraper Swing</button>
        <button type="button" class="media-chip" data-prompt="Tony Stark arc reactor pulsing with bright blue electric energy and plasma arcs in high tech lab">⚡ Arc Reactor Pulse</button>
        <button type="button" class="media-chip" data-prompt="Futuristic holographic globe spinning in mid-air with glowing data connections and cybernetic matrix">🌐 Hologram Orbit</button>
        <button type="button" class="media-chip" data-prompt="Cyberpunk drone flythrough of futuristic metropolis with flying cars and giant neon billboards">🚀 Neon City Flythrough</button>
      </div>

      <!-- Video Prompt Input -->
      <div class="media-section-label" style="margin-top: 10px;">VIDEO PROMPT:</div>
      <textarea id="video-prompt-input" class="media-prompt-textarea" rows="3" placeholder="Describe the scene and motion you want to render in video (e.g. Spider-Man backflip off a crane in neon rain...)..."></textarea>

      <!-- Motion Styles -->
      <div class="media-section-label" style="margin-top: 10px;">CAMERA MOTION DYNAMICS:</div>
      <div class="media-pill-row" id="video-motion-pills">
        <button type="button" class="media-pill-btn active" data-motion="cinematic-orbit">Cinematic Orbit</button>
        <button type="button" class="media-pill-btn" data-motion="pan-zoom">Dynamic Pan &amp; Zoom</button>
        <button type="button" class="media-pill-btn" data-motion="cyber-pulsar">Cybernetic Pulsar</button>
        <button type="button" class="media-pill-btn" data-motion="matrix-dolly">Matrix Dolly Zoom</button>
      </div>

      <!-- Duration & Frame Rate -->
      <div class="media-section-label" style="margin-top: 10px;">VIDEO SPECS:</div>
      <div class="media-pill-row" id="video-specs-pills">
        <button type="button" class="media-pill-btn active" data-fps="24">24 FPS (Cinematic Smooth)</button>
        <button type="button" class="media-pill-btn" data-fps="30">30 FPS (Standard)</button>
        <button type="button" class="media-pill-btn active" data-duration="4.0">4.0s Duration</button>
      </div>

      <!-- Render Video Button -->
      <button type="button" id="btn-generate-video" class="media-primary-btn" style="background: linear-gradient(135deg, #00E5FF 0%, #3B82F6 100%); box-shadow: 0 0 20px rgba(0, 229, 255, 0.45); margin-top: 14px;">
        <span class="btn-spinner" id="video-spinner" style="display: none;"></span>
        <span class="btn-label" id="video-btn-label">🎬 RENDER LTX-VIDEO CLIP</span>
      </button>

      <!-- Video Status & Progress -->
      <div id="video-status-bar" class="media-status-bar" style="display: none;">
        <span class="media-status-pulse" style="background: #00E5FF; box-shadow: 0 0 8px #00E5FF;"></span>
        <span id="video-status-text">Synthesizing 24 FPS temporal MP4 video frames...</span>
      </div>

      <!-- Video Output Box -->
      <div id="video-output-card" class="media-output-card" style="display: none;">
        <div class="media-card-top">
          <span class="media-card-tag" style="color: #00E5FF;">LTX-VIDEO SYNTHESIZER</span>
          <span id="video-meta-time" class="media-card-meta">--</span>
        </div>
        <div class="media-vid-container">
          <video id="video-output-preview" controls autoplay loop playsinline></video>
        </div>
        <div class="media-card-actions">
          <a id="video-download-link" href="#" download="ltx_video.mp4" class="media-action-btn media-download-btn" style="border-color: #00E5FF; color: #00E5FF;">⬇️ Download MP4</a>
          <button type="button" id="btn-copy-video-link" class="media-action-btn">📋 Copy URL</button>
        </div>
      </div>
    </div>

    <!-- TAB 3: MEDIA VAULT & GALLERY -->
    <div id="tab-media-gallery" class="media-tab-pane" style="display: none;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <div class="media-filter-row">
          <button type="button" class="media-filter-btn active" data-filter="all" id="filter-all">All (<span id="count-all">0</span>)</button>
          <button type="button" class="media-filter-btn" data-filter="images" id="filter-images">Images (<span id="count-images">0</span>)</button>
          <button type="button" class="media-filter-btn" data-filter="videos" id="filter-videos">Videos (<span id="count-videos">0</span>)</button>
        </div>
        <button type="button" id="btn-refresh-gallery" class="media-refresh-btn" title="Refresh Media Gallery">🔄 Refresh</button>
      </div>

      <div id="gallery-grid" class="gallery-grid">
        <div class="gallery-empty-state" style="color: rgba(255,255,255,0.4); text-align: center; padding: 30px; font-size: 12px;">Loading generated media...</div>
      </div>
    </div>
  </div>
"""
    if '<nav id="spider-dock-bar"' not in html:
        biometric_anchor = 'id="biometric-webcam-video"'
        idx = html.find(biometric_anchor)
        if idx != -1:
            div_start = html.rfind('<video', 0, idx)
            html = html[:div_start] + dock_and_drawer_html + html[div_start:]
            print("✓ Spider Dock Bar & Media Studio Drawer HTML inserted.")

    # Write updated index.html
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("✓ frontend/index.html updated successfully.")

if __name__ == "__main__":
    apply_updates()
