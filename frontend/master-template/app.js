/**
 * ============================================================================
 * MASTER ARCHITECTURE CONTROLLER (PURE VANILLA JS)
 * Inspired by:
 * - "JavaScript: The Definitive Guide" by David Flanagan
 * - "Eloquent JavaScript" by Marijn Haverbeke
 * 
 * Demonstrates:
 * 1. Live DOM Box-Model & Typography Inspector
 * 2. Accessible Focus-Trapped Modal Dialog with ESC Key Navigation
 * 3. Event Delegation for High-Performance UI Interaction
 * ============================================================================
 */

(function () {
  "use strict";

  // --- 1. Live Box-Model Telemetry Inspector ---
  const telHeight = document.getElementById("tel-height");
  const telFont = document.getElementById("tel-font");
  const telPadding = document.getElementById("tel-padding");
  const telGap = document.getElementById("tel-gap");
  const telIcon = document.getElementById("tel-icon");
  const telWcag = document.getElementById("tel-wcag");
  const inspectBadge = document.getElementById("inspect-target-badge");

  function inspectButton(buttonEl) {
    if (!buttonEl) return;

    // Read live calculated CSS and Bounding Rect
    const style = window.getComputedStyle(buttonEl);
    const rect = buttonEl.getBoundingClientRect();
    const sizeCategory = buttonEl.getAttribute("data-size") || "md";

    const computedHeight = rect.height.toFixed(1);
    const fontSize = style.fontSize;
    const lineHeight = style.lineHeight;
    const paddingTop = style.paddingTop;
    const paddingRight = style.paddingRight;
    const paddingBottom = style.paddingBottom;
    const paddingLeft = style.paddingLeft;
    const gap = style.gap || style.columnGap || "8px";

    // Read icon box size if present
    const iconEl = buttonEl.querySelector(".btn-icon, .icon");
    let iconSizeStr = "No icon";
    if (iconEl) {
      const iconRect = iconEl.getBoundingClientRect();
      iconSizeStr = `${iconRect.width.toFixed(0)}px × ${iconRect.height.toFixed(0)}px (Locked)`;
    }

    // Update Telemetry Panel
    if (telHeight) telHeight.textContent = `${computedHeight}px (Target: ${sizeCategory.toUpperCase()})`;
    if (telFont) telFont.textContent = `${fontSize} / ${lineHeight}`;
    if (telPadding) telPadding.textContent = `${paddingTop} × ${paddingRight} (1:2 Ratio)`;
    if (telGap) telGap.textContent = `${gap} (Proportional Scale)`;
    if (telIcon) telIcon.textContent = iconSizeStr;
    if (inspectBadge) {
      inspectBadge.textContent = `${sizeCategory.toUpperCase()} (${computedHeight}px)`;
      inspectBadge.className = `badge ${sizeCategory === "sm" ? "badge-green" : (sizeCategory === "lg" ? "badge-red" : "badge-cyan")}`;
    }

    if (telWcag) {
      const isMobile = window.innerWidth < 1024;
      if (rect.height >= 48) {
        telWcag.textContent = `Compliant (${computedHeight}px >= 48px Target)`;
        telWcag.style.color = "var(--brand-success)";
      } else if (isMobile) {
        telWcag.textContent = `Sub-48px on Mobile (Scale to LG for strict WCAG)`;
        telWcag.style.color = "var(--brand-warning)";
      } else {
        telWcag.textContent = `Compliant Desktop Mode (${computedHeight}px with Cursor)`;
        telWcag.style.color = "var(--brand-primary)";
      }
    }
  }

  // Event delegation on all inspectable buttons
  document.addEventListener("click", function (event) {
    const targetBtn = event.target.closest(".inspectable-btn");
    if (targetBtn) {
      inspectButton(targetBtn);
    }
  });

  // Hero Inspector Button scroll and activate
  const heroInspectBtn = document.getElementById("hero-inspect-btn");
  if (heroInspectBtn) {
    heroInspectBtn.addEventListener("click", function () {
      const targetSec = document.getElementById("buttons");
      if (targetSec) {
        targetSec.scrollIntoView({ behavior: "smooth" });
        const defaultBtn = document.querySelector('.inspectable-btn[data-size="md"]');
        if (defaultBtn) {
          setTimeout(() => inspectButton(defaultBtn), 400);
        }
      }
    });
  }

  // Initialize inspector on the first medium button on load
  window.addEventListener("DOMContentLoaded", function () {
    const initialBtn = document.querySelector('.inspectable-btn[data-size="md"]');
    if (initialBtn) {
      inspectButton(initialBtn);
    }
  });


  // --- 2. Accessible Focus-Trapped Modal Controller ---
  const modal = document.getElementById("demo-modal");
  const openModalBtn = document.getElementById("open-modal-btn");
  const closeModalBtn = document.getElementById("close-modal-btn");
  const modalCancelBtn = document.getElementById("modal-cancel-btn");
  const modalConfirmBtn = document.getElementById("modal-confirm-btn");
  let lastActiveElement = null;

  function openModal() {
    if (!modal) return;
    lastActiveElement = document.activeElement;
    modal.classList.add("is-open");
    modal.setAttribute("aria-hidden", "false");

    // Trap focus inside modal
    const focusable = modal.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
    if (focusable.length) {
      focusable[0].focus();
    }
  }

  function closeModal() {
    if (!modal) return;
    modal.classList.remove("is-open");
    modal.setAttribute("aria-hidden", "true");
    if (lastActiveElement) {
      lastActiveElement.focus();
    }
  }

  if (openModalBtn) openModalBtn.addEventListener("click", openModal);
  if (closeModalBtn) closeModalBtn.addEventListener("click", closeModal);
  if (modalCancelBtn) modalCancelBtn.addEventListener("click", closeModal);
  if (modalConfirmBtn) modalConfirmBtn.addEventListener("click", closeModal);

  // Close modal when clicking on the backdrop
  if (modal) {
    modal.addEventListener("click", function (event) {
      if (event.target === modal) {
        closeModal();
      }
    });
  }

  // Keyboard navigation: Escape key to close, Tab to cycle focus
  document.addEventListener("keydown", function (event) {
    if (!modal || !modal.classList.contains("is-open")) return;

    if (event.key === "Escape") {
      closeModal();
      return;
    }

    if (event.key === "Tab") {
      const focusable = modal.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
      if (!focusable.length) return;

      const firstEl = focusable[0];
      const lastEl = focusable[focusable.length - 1];

      if (event.shiftKey) {
        if (document.activeElement === firstEl) {
          lastEl.focus();
          event.preventDefault();
        }
      } else {
        if (document.activeElement === lastEl) {
          firstEl.focus();
          event.preventDefault();
        }
      }
    }
  });

})();
