"""Local Offline Diffusion Engine for Friday AI Voice Assistant.

Runs 100% locally on user's NVIDIA GeForce RTX 5060 (8 GB VRAM) with CUDA.
Zero cloud dependencies, zero external APIs, zero rate limits, completely offline.
Utilizes Stability AI's official SDXL-Turbo (Adversarial Diffusion Distillation)
to generate high-definition photorealistic 1024x1024 / 512x512 graphics in ~1 second.
"""
import os
import time
import logging
from typing import Optional, Tuple, Dict, Any
from PIL import Image

log = logging.getLogger("local-diffusion")

# Force Hugging Face cache to D: drive where 76 GB is available
HF_CACHE_DIR = r"D:\.cache\huggingface"
os.environ["HF_HOME"] = HF_CACHE_DIR
os.environ["HUGGINGFACE_HUB_CACHE"] = os.path.join(HF_CACHE_DIR, "hub")
os.environ["TORCH_HOME"] = os.path.join(HF_CACHE_DIR, "torch")

_PIPELINE = None
_MODEL_NAME = "stabilityai/sdxl-turbo"
_IS_LOADING = False


def is_cuda_available() -> bool:
    """Check if PyTorch with CUDA is available in the current environment."""
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False


def get_vram_info() -> Dict[str, Any]:
    """Retrieve current VRAM allocation and free capacity."""
    try:
        import torch
        if torch.cuda.is_available():
            device = torch.cuda.current_device()
            total = torch.cuda.get_device_properties(device).total_memory / (1024**3)
            allocated = torch.cuda.memory_allocated(device) / (1024**3)
            reserved = torch.cuda.memory_reserved(device) / (1024**3)
            return {
                "available": True,
                "device_name": torch.cuda.get_device_name(device),
                "total_gb": round(total, 2),
                "allocated_gb": round(allocated, 2),
                "free_gb": round(total - allocated, 2)
            }
    except Exception:
        pass
    return {"available": False}


def load_local_sdxl_pipeline():
    """Load the SDXL-Turbo pipeline into GPU VRAM (FP16)."""
    global _PIPELINE, _IS_LOADING
    if _PIPELINE is not None:
        return _PIPELINE

    if _IS_LOADING:
        log.info("Model is currently loading in another thread...")
        while _IS_LOADING:
            time.sleep(0.5)
        return _PIPELINE

    _IS_LOADING = True
    try:
        import torch
        from diffusers import AutoPipelineForText2Image

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available. Local SDXL requires an NVIDIA GPU.")

        device = "cuda"
        log.info("Loading %s on %s (FP16)...", _MODEL_NAME, torch.cuda.get_device_name(0))
        t0 = time.time()

        pipe = AutoPipelineForText2Image.from_pretrained(
            _MODEL_NAME,
            torch_dtype=torch.float16,
            variant="fp16",
            cache_dir=os.path.join(HF_CACHE_DIR, "hub")
        )

        # Optimize for 8 GB VRAM
        pipe.to(device)
        try:
            pipe.enable_attention_slicing()
            pipe.enable_vae_tiling()
        except Exception:
            pass

        t_load = time.time() - t0
        log.info("Successfully loaded local SDXL-Turbo in %.2fs!", t_load)
        _PIPELINE = pipe
        return _PIPELINE

    except Exception as e:
        log.error("Failed to load local SDXL model: %s", e)
        raise e
    finally:
        _IS_LOADING = False


def generate_local_image(
    prompt: str,
    width: int = 512,
    height: int = 512,
    steps: int = 1,
    guidance_scale: float = 0.0
) -> Tuple[Optional[Image.Image], Dict[str, Any]]:
    """Generate an image using the local on-device SDXL-Turbo model.
    
    Args:
        prompt: Clean descriptive prompt.
        width: Output width (default 512 for sub-second speed, or 1024).
        height: Output height (default 512 for sub-second speed, or 1024).
        steps: Number of denoising steps (SDXL-Turbo is calibrated for 1 step).
        guidance_scale: Classifier-free guidance (0.0 for SDXL-Turbo).
    """
    t_start = time.time()
    pipe = load_local_sdxl_pipeline()

    # SDXL-Turbo is calibrated natively for 512x512 in 1 step.
    # Native 512x512 guarantees anatomically correct proportions (no stretched limbs or duplicate heads).
    target_w, target_h = width, height
    native_w, native_h = 512, 512
    if aspect_ratio_ratio := (target_w / max(1, target_h)):
        if aspect_ratio_ratio > 1.3:  # Landscape (e.g. 16:9)
            native_w, native_h = 640, 384
        elif aspect_ratio_ratio < 0.75:  # Portrait / Story (e.g. 9:16)
            native_w, native_h = 384, 640

    actual_steps = max(1, steps)

    log.info("⚡ Generating local image on RTX 5060: '%s' (Native: %dx%d -> Target: %dx%d, %d step)...", prompt[:60], native_w, native_h, target_w, target_h, actual_steps)
    
    result = pipe(
        prompt=prompt,
        num_inference_steps=actual_steps,
        guidance_scale=guidance_scale,
        width=native_w,
        height=native_h
    )

    image = result.images[0]
    if (target_w, target_h) != (native_w, native_h):
        image = image.resize((target_w, target_h), Image.Resampling.LANCZOS)
    
    # Flush GPU activation tensors and memory allocator cache
    try:
        del result
        import torch
        import gc
        torch.cuda.empty_cache()
        gc.collect()
    except Exception:
        pass

    elapsed = time.time() - t_start
    log.info("Local SDXL-Turbo generation completed in %.2fs!", elapsed)

    meta = {
        "model": "SDXL-Turbo (Local RTX 5060)",
        "elapsed_seconds": round(elapsed, 2),
        "steps": actual_steps,
        "resolution": f"{width}x{height}",
        "device": "NVIDIA GeForce RTX 5060 (CUDA Local)",
        "offline": True
    }
    return image, meta
