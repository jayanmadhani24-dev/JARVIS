"""DALL-E 3 image generation — saves locally and auto-opens."""

import logging
import subprocess
from datetime import datetime
from pathlib import Path

import config
from cost_tracker import log_image_gen

logger = logging.getLogger(__name__)

_client = None


def _get_client():
    global _client
    if _client is None:
        from openai import OpenAI
        _client = OpenAI(api_key=config.OPENAI_API_KEY, timeout=60.0)
    return _client


def generate_image(prompt: str, size: str = "1024x1024", quality: str = "standard") -> str:
    """Generate an image with DALL-E 3 and save to generated_files/."""
    try:
        client = _get_client()
        resp = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size=size,
            quality=quality,
            n=1,
        )
        image_url = resp.data[0].url
        revised_prompt = resp.data[0].revised_prompt or prompt

        # Download and save
        import requests
        img_data = requests.get(image_url, timeout=30).content
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"image_{ts}.png"
        out_path = config.GENERATED_FILES / filename
        out_path.write_bytes(img_data)
        
        # Save prompt metadata sidecar
        meta_path = out_path.with_suffix(".txt")
        meta_path.write_text(f"Original Prompt: {prompt}\nRevised Prompt: {revised_prompt}", encoding="utf-8")

        model_key = f"dall-e-3-{quality}"
        log_image_gen(model_key)

        # Open the image natively
        import os
        try:
            os.startfile(out_path)
        except Exception as e:
            logger.warning("Could not open image automatically: %s", e)

        return f"![Generated Image]({out_path.as_uri()})\n\n**Revised prompt:** {revised_prompt}"
    except Exception as e:
        import openai
        if isinstance(e, openai.AuthenticationError):
            return "I couldn't generate the image because your OpenAI API key is missing or invalid. Please check your .env file."
        return f"Image generation error: {e}"
