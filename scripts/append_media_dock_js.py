import os
import sys

js_path = os.path.join("frontend", "main.js")

dock_media_js = """

// =========================================================================
// SPIDER-COMMAND DOCK BAR & CREATIVE MEDIA STUDIO CONTROLLER
// =========================================================================

let activeMediaTab = "tab-image-studio";
let selectedImageStyle = "photorealistic";
let selectedImageRatio = "1:1";
let selectedVideoMotion = "cinematic-orbit";
let selectedVideoFps = 24;
let activeGalleryFilter = "all";
let cachedGalleryData = { images: [], videos: [] };

function openMediaStudioDrawer(tab = "image") {
  const drawer = $("media-studio-drawer");
  if (!drawer) return;
  drawer.classList.add("open");
  document.body.classList.add("drawer-open");
  const bd = $("drawer-backdrop");
  if (bd) bd.classList.add("open");

  if (tab === "video") {
    switchMediaStudioTab("tab-video-studio");
  } else if (tab === "gallery") {
    switchMediaStudioTab("tab-media-gallery");
  } else {
    switchMediaStudioTab("tab-image-studio");
  }
}

function closeMediaStudioDrawer() {
  const drawer = $("media-studio-drawer");
  if (drawer) drawer.classList.remove("open");
  document.body.classList.remove("drawer-open");
  const bd = $("drawer-backdrop");
  const otherOpen = document.querySelector(".github-drawer.open, .rag-drawer.open, .code-drawer.open, .linkedin-drawer.open");
  if (bd && !otherOpen) bd.classList.remove("open");
}

function switchMediaStudioTab(tabId) {
  activeMediaTab = tabId;
  const tabBtns = [
    { btn: $("tab-btn-image-studio"), pane: $("tab-image-studio") },
    { btn: $("tab-btn-video-studio"), pane: $("tab-video-studio") },
    { btn: $("tab-btn-media-gallery"), pane: $("tab-media-gallery") }
  ];

  tabBtns.forEach(({ btn, pane }) => {
    if (pane) {
      if (pane.id === tabId) {
        pane.style.display = "flex";
        pane.classList.add("active");
      } else {
        pane.style.display = "none";
        pane.classList.remove("active");
      }
    }
    if (btn) {
      if (btn.getAttribute("data-media-tab") === tabId) {
        btn.classList.add("active");
      } else {
        btn.classList.remove("active");
      }
    }
  });

  if (tabId === "tab-media-gallery") {
    loadMediaGallery();
  }
}

async function loadMediaGallery() {
  const grid = $("gallery-grid");
  const totalCountEl = $("gallery-total-count");
  const countAllEl = $("count-all");
  const countImgEl = $("count-images");
  const countVidEl = $("count-videos");

  try {
    const res = await fetch("/api/media/gallery");
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    cachedGalleryData = data;

    const images = data.images || [];
    const videos = data.videos || [];
    const total = images.length + videos.length;

    if (totalCountEl) totalCountEl.textContent = total;
    if (countAllEl) countAllEl.textContent = total;
    if (countImgEl) countImgEl.textContent = images.length;
    if (countVidEl) countVidEl.textContent = videos.length;

    renderGalleryGrid();
  } catch (err) {
    if (grid) {
      grid.innerHTML = `<div class="gallery-empty-state" style="color: #FF5252; text-align: center; padding: 24px;">Failed to load media vault: ${err.message}</div>`;
    }
  }
}

function renderGalleryGrid() {
  const grid = $("gallery-grid");
  if (!grid) return;

  const images = cachedGalleryData.images || [];
  const videos = cachedGalleryData.videos || [];

  let items = [];
  if (activeGalleryFilter === "images") {
    items = images;
  } else if (activeGalleryFilter === "videos") {
    items = videos;
  } else {
    items = [...images, ...videos].sort((a, b) => (b.mtime || 0) - (a.mtime || 0));
  }

  if (items.length === 0) {
    grid.innerHTML = `<div class="gallery-empty-state" style="color: rgba(255,255,255,0.4); text-align: center; padding: 30px; font-size: 13px; grid-column: 1 / -1;">No generated media found. Create your first image or video above!</div>`;
    return;
  }

  grid.innerHTML = "";
  items.forEach(item => {
    const card = document.createElement("div");
    card.className = "gallery-item-card";

    const isVideo = item.type === "video";
    const badgeLabel = isVideo ? "🎬 LTX VIDEO" : "🖼️ FLUX.1";
    const dateStr = item.mtime ? new Date(item.mtime * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "Just now";
    const sizeKb = item.size ? Math.round(item.size / 1024) + " KB" : "";

    card.innerHTML = `
      <div class="gallery-thumb-wrap">
        ${isVideo 
          ? `<video src="${item.url}" muted preload="metadata" onmouseover="this.play()" onmouseout="this.pause();this.currentTime=0;"></video>`
          : `<img src="${item.url}" alt="${item.filename}" loading="lazy" />`
        }
        <span class="gallery-item-badge">${badgeLabel}</span>
      </div>
      <div class="gallery-item-info">
        <div class="gallery-item-name" title="${item.filename}">${item.filename}</div>
        <div class="gallery-item-meta">
          <span>${dateStr}</span>
          <span>${sizeKb}</span>
        </div>
        <div class="gallery-item-btn-row">
          <a href="${item.url}" target="_blank" class="gallery-card-btn" title="View full size">View</a>
          <a href="${item.url}" download="${item.filename}" class="gallery-card-btn" style="border-color: rgba(0,229,255,0.4); color: #00E5FF;" title="Download">⬇ Save</a>
        </div>
      </div>
    `;
    grid.appendChild(card);
  });
}

async function handleGenerateImage() {
  const promptInput = $("image-prompt-input");
  const prompt = (promptInput ? promptInput.value : "").trim();
  if (!prompt) {
    alert("Please enter an image prompt first.");
    if (promptInput) promptInput.focus();
    return;
  }

  const btn = $("btn-generate-image");
  const spinner = $("image-spinner");
  const label = $("image-btn-label");
  const statusBar = $("image-status-bar");
  const statusText = $("image-status-text");
  const outputCard = $("image-output-card");
  const previewImg = $("image-output-preview");
  const downloadLink = $("image-download-link");
  const metaTime = $("image-meta-time");

  try {
    if (btn) btn.disabled = true;
    if (spinner) spinner.style.display = "inline-block";
    if (label) label.textContent = "SYNTHESIZING FLUX.1 IMAGE...";
    if (statusBar) statusBar.style.display = "flex";
    if (statusText) statusText.textContent = "Running FLUX.1 latent diffusion engine...";
    if (outputCard) outputCard.style.display = "none";

    const tStart = performance.now();
    const res = await fetch("/api/media/generate-image", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: prompt,
        style: selectedImageStyle,
        aspect_ratio: selectedImageRatio
      })
    });

    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    if (!data.success) throw new Error(data.error || "Image generation failed.");

    const durationSec = ((performance.now() - tStart) / 1000).toFixed(1);

    if (previewImg) previewImg.src = data.url;
    if (downloadLink) {
      downloadLink.href = data.url;
      downloadLink.download = data.filename || "flux_image.png";
    }
    if (metaTime) metaTime.textContent = `${durationSec}s • ${data.style || selectedImageStyle}`;
    if (outputCard) outputCard.style.display = "flex";

    if (typeof renderMediaCardInTranscript === "function") {
      renderMediaCardInTranscript(data);
    }

    if (statusBar) statusBar.style.display = "none";
  } catch (err) {
    if (statusBar) {
      statusBar.style.display = "flex";
      statusBar.style.borderColor = "#FF5252";
    }
    if (statusText) statusText.textContent = "Error: " + err.message;
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = "none";
    if (label) label.textContent = "🎨 GENERATE FLUX.1 IMAGE";
  }
}

async function handleGenerateVideo() {
  const promptInput = $("video-prompt-input");
  const prompt = (promptInput ? promptInput.value : "").trim();
  if (!prompt) {
    alert("Please enter a video prompt first.");
    if (promptInput) promptInput.focus();
    return;
  }

  const btn = $("btn-generate-video");
  const spinner = $("video-spinner");
  const label = $("video-btn-label");
  const statusBar = $("video-status-bar");
  const statusText = $("video-status-text");
  const outputCard = $("video-output-card");
  const previewVid = $("video-output-preview");
  const downloadLink = $("video-download-link");
  const metaTime = $("video-meta-time");

  try {
    if (btn) btn.disabled = true;
    if (spinner) spinner.style.display = "inline-block";
    if (label) label.textContent = "RENDERING LTX-VIDEO...";
    if (statusBar) statusBar.style.display = "flex";
    if (statusText) statusText.textContent = "Synthesizing 24 FPS temporal MP4 video frames...";
    if (outputCard) outputCard.style.display = "none";

    const tStart = performance.now();
    const res = await fetch("/api/media/generate-video", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: prompt,
        motion_style: selectedVideoMotion,
        fps: selectedVideoFps,
        duration_sec: 4.0
      })
    });

    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    if (!data.success) throw new Error(data.error || "Video generation failed.");

    const durationSec = ((performance.now() - tStart) / 1000).toFixed(1);

    if (previewVid) {
      previewVid.src = data.url;
      previewVid.play().catch(() => {});
    }
    if (downloadLink) {
      downloadLink.href = data.url;
      downloadLink.download = data.filename || "ltx_video.mp4";
    }
    if (metaTime) metaTime.textContent = `${durationSec}s • 24 FPS`;
    if (outputCard) outputCard.style.display = "flex";

    if (typeof renderMediaCardInTranscript === "function") {
      renderMediaCardInTranscript(data);
    }

    if (statusBar) statusBar.style.display = "none";
  } catch (err) {
    if (statusBar) {
      statusBar.style.display = "flex";
      statusBar.style.borderColor = "#FF5252";
    }
    if (statusText) statusText.textContent = "Error: " + err.message;
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = "none";
    if (label) label.textContent = "🎬 RENDER LTX-VIDEO CLIP";
  }
}

function initMediaStudio() {
  const tabImageBtn = $("tab-btn-image-studio");
  const tabVideoBtn = $("tab-btn-video-studio");
  const tabGalleryBtn = $("tab-btn-media-gallery");
  if (tabImageBtn) tabImageBtn.addEventListener("click", () => switchMediaStudioTab("tab-image-studio"));
  if (tabVideoBtn) tabVideoBtn.addEventListener("click", () => switchMediaStudioTab("tab-video-studio"));
  if (tabGalleryBtn) tabGalleryBtn.addEventListener("click", () => switchMediaStudioTab("tab-media-gallery"));

  const closeBtn = $("close-media-studio-drawer");
  if (closeBtn) closeBtn.addEventListener("click", closeMediaStudioDrawer);

  document.querySelectorAll(".media-chip").forEach(chip => {
    chip.addEventListener("click", () => {
      const p = chip.getAttribute("data-prompt");
      const parentPane = chip.closest(".media-tab-pane");
      if (parentPane && parentPane.id === "tab-video-studio") {
        const vidInput = $("video-prompt-input");
        if (vidInput) vidInput.value = p;
      } else {
        const imgInput = $("image-prompt-input");
        if (imgInput) imgInput.value = p;
      }
    });
  });

  const styleContainer = $("image-style-pills");
  if (styleContainer) {
    styleContainer.querySelectorAll(".media-pill-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        styleContainer.querySelectorAll(".media-pill-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedImageStyle = btn.getAttribute("data-style") || "photorealistic";
      });
    });
  }

  const ratioContainer = $("image-ratio-pills");
  if (ratioContainer) {
    ratioContainer.querySelectorAll(".media-pill-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        ratioContainer.querySelectorAll(".media-pill-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedImageRatio = btn.getAttribute("data-ratio") || "1:1";
      });
    });
  }

  const motionContainer = $("video-motion-pills");
  if (motionContainer) {
    motionContainer.querySelectorAll(".media-pill-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        motionContainer.querySelectorAll(".media-pill-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedVideoMotion = btn.getAttribute("data-motion") || "cinematic-orbit";
      });
    });
  }

  const specsContainer = $("video-specs-pills");
  if (specsContainer) {
    specsContainer.querySelectorAll(".media-pill-btn[data-fps]").forEach(btn => {
      btn.addEventListener("click", () => {
        specsContainer.querySelectorAll(".media-pill-btn[data-fps]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedVideoFps = parseInt(btn.getAttribute("data-fps") || "24", 10);
      });
    });
  }

  const genImgBtn = $("btn-generate-image");
  if (genImgBtn) genImgBtn.addEventListener("click", handleGenerateImage);

  const genVidBtn = $("btn-generate-video");
  if (genVidBtn) genVidBtn.addEventListener("click", handleGenerateVideo);

  const copyImgBtn = $("btn-copy-image-link");
  if (copyImgBtn) {
    copyImgBtn.addEventListener("click", () => {
      const previewImg = $("image-output-preview");
      if (previewImg && previewImg.src) {
        navigator.clipboard.writeText(previewImg.src);
        copyImgBtn.textContent = "✓ Copied!";
        setTimeout(() => copyImgBtn.textContent = "📋 Copy URL", 1500);
      }
    });
  }

  const copyVidBtn = $("btn-copy-video-link");
  if (copyVidBtn) {
    copyVidBtn.addEventListener("click", () => {
      const previewVid = $("video-output-preview");
      if (previewVid && previewVid.src) {
        navigator.clipboard.writeText(previewVid.src);
        copyVidBtn.textContent = "✓ Copied!";
        setTimeout(() => copyVidBtn.textContent = "📋 Copy URL", 1500);
      }
    });
  }

  const fsImgBtn = $("btn-fullscreen-image");
  if (fsImgBtn) {
    fsImgBtn.addEventListener("click", () => {
      const previewImg = $("image-output-preview");
      if (previewImg && previewImg.src) {
        window.open(previewImg.src, "_blank");
      }
    });
  }

  const fAll = $("filter-all");
  const fImages = $("filter-images");
  const fVideos = $("filter-videos");
  [fAll, fImages, fVideos].forEach(fBtn => {
    if (fBtn) {
      fBtn.addEventListener("click", () => {
        [fAll, fImages, fVideos].forEach(b => { if (b) b.classList.remove("active"); });
        fBtn.classList.add("active");
        activeGalleryFilter = fBtn.getAttribute("data-filter") || "all";
        renderGalleryGrid();
      });
    }
  });

  const refreshBtn = $("btn-refresh-gallery");
  if (refreshBtn) refreshBtn.addEventListener("click", loadMediaGallery);

  const menuImg = $("menu-item-image-studio");
  if (menuImg) menuImg.addEventListener("click", () => {
    const agentsMenu = $("agents-dropdown-menu");
    if (agentsMenu) agentsMenu.classList.remove("open");
    openMediaStudioDrawer("image");
  });

  const menuVid = $("menu-item-video-studio");
  if (menuVid) menuVid.addEventListener("click", () => {
    const agentsMenu = $("agents-dropdown-menu");
    if (agentsMenu) agentsMenu.classList.remove("open");
    openMediaStudioDrawer("video");
  });

  const composerImg = $("menu-create-image");
  if (composerImg) composerImg.addEventListener("click", () => {
    const popup = $("composer-popup-menu");
    if (popup) popup.style.display = "none";
    openMediaStudioDrawer("image");
  });

  const composerVid = $("menu-create-video");
  if (composerVid) composerVid.addEventListener("click", () => {
    const popup = $("composer-popup-menu");
    if (popup) popup.style.display = "none";
    openMediaStudioDrawer("video");
  });

  loadMediaGallery();
}

function initSpiderDockBar() {
  const dockImg = $("dock-btn-image");
  if (dockImg) dockImg.addEventListener("click", () => openMediaStudioDrawer("image"));

  const dockVid = $("dock-btn-video");
  if (dockVid) dockVid.addEventListener("click", () => openMediaStudioDrawer("video"));

  const dockGal = $("dock-btn-gallery");
  if (dockGal) dockGal.addEventListener("click", () => openMediaStudioDrawer("gallery"));

  const dockSwarm = $("dock-btn-swarm");
  if (dockSwarm) {
    dockSwarm.addEventListener("click", () => {
      const swarmDrawer = $("agents-hub-drawer");
      if (swarmDrawer) {
        swarmDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", swarmDrawer.classList.contains("open"));
      }
    });
  }

  const dockCode = $("dock-btn-code");
  if (dockCode) {
    dockCode.addEventListener("click", () => {
      const codeDrawer = $("code-drawer");
      if (codeDrawer) {
        codeDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", codeDrawer.classList.contains("open"));
      }
    });
  }

  const dockLi = $("dock-btn-linkedin");
  if (dockLi) {
    dockLi.addEventListener("click", () => {
      const liDrawer = $("linkedin-drawer");
      if (liDrawer) {
        liDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", liDrawer.classList.contains("open"));
      }
    });
  }

  const dockTrade = $("dock-btn-trading");
  if (dockTrade) {
    dockTrade.addEventListener("click", () => {
      const tradeDrawer = $("trading-drawer");
      if (tradeDrawer) {
        tradeDrawer.style.display = (tradeDrawer.style.display === "none" || !tradeDrawer.style.display) ? "flex" : "none";
      }
    });
  }

  const dockRag = $("dock-btn-rag");
  if (dockRag) {
    dockRag.addEventListener("click", () => {
      const ragDrawer = $("rag-drawer");
      if (ragDrawer) {
        ragDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", ragDrawer.classList.contains("open"));
        if (typeof loadRagStats === "function") loadRagStats();
      }
    });
  }

  const dockScratch = $("dock-btn-scratchpad");
  if (dockScratch) {
    dockScratch.addEventListener("click", () => {
      const scDrawer = $("scratchpad-drawer");
      if (scDrawer) {
        scDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", scDrawer.classList.contains("open"));
      }
    });
  }

  const dockVision = $("dock-btn-vision");
  if (dockVision) {
    dockVision.addEventListener("click", () => {
      if (typeof triggerVisionScreenAnalysis === "function") {
        triggerVisionScreenAnalysis();
      } else {
        const talkBtn = $("talk");
        if (talkBtn) talkBtn.click();
      }
    });
  }

  const dockVoice = $("dock-btn-voice");
  if (dockVoice) {
    dockVoice.addEventListener("click", () => {
      const talkBtn = $("talk");
      if (talkBtn) talkBtn.click();
    });
  }

  window.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.shiftKey) {
      if (e.key === "I" || e.key === "i") {
        e.preventDefault();
        openMediaStudioDrawer("image");
      } else if (e.key === "V" || e.key === "v") {
        e.preventDefault();
        openMediaStudioDrawer("video");
      } else if (e.key === "G" || e.key === "g") {
        e.preventDefault();
        openMediaStudioDrawer("gallery");
      }
    } else if (e.key === "Escape") {
      closeMediaStudioDrawer();
    }
  });

  const bd = $("drawer-backdrop");
  if (bd) {
    bd.addEventListener("click", () => closeMediaStudioDrawer());
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => {
    initSpiderDockBar();
    initMediaStudio();
  });
} else {
  initSpiderDockBar();
  initMediaStudio();
}
"""

with open(js_path, "r", encoding="utf-8") as f:
    orig_js = f.read()

if "initSpiderDockBar" not in orig_js:
    with open(js_path, "a", encoding="utf-8") as f:
        f.write(dock_media_js)
    print("✓ Dock Bar & Media Studio JavaScript logic appended to frontend/main.js.")
else:
    print("Dock Bar JS already present in main.js.")
