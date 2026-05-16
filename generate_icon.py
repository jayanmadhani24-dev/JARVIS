"""Generate ARIA icon (icon.png + icon.ico). Run: python generate_icon.py"""

from PIL import Image, ImageDraw, ImageFilter


def make_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # Rounded square background
    r = size // 6
    bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bg_draw = ImageDraw.Draw(bg)
    bg_draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=(9, 9, 15, 255))
    img = Image.alpha_composite(img, bg)

    # Orb blobs — colorful overlapping circles with Gaussian blur
    cx, cy = size / 2, size / 2
    pr = size * 0.32  # primary radius

    blobs = [
        (cx - pr * 1.1, cy - pr * 1.1, cx + pr * 0.2, cy + pr * 0.2, (255, 107, 157, 200)),
        (cx - pr * 0.1, cy - pr * 1.0, cx + pr * 1.1, cy + pr * 0.2, (107, 197, 255, 185)),
        (cx - pr * 0.7, cy - pr * 0.2, cx + pr * 0.7, cy + pr * 1.2, (255, 224, 102, 155)),
        (cx - pr * 0.55, cy - pr * 0.55, cx + pr * 0.55, cy + pr * 0.55, (182, 107, 255, 190)),
    ]
    blur_r = max(2, size // 9)

    for x0, y0, x1, y1, color in blobs:
        blob = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        bdraw = ImageDraw.Draw(blob)
        bdraw.ellipse([int(x0), int(y0), int(x1), int(y1)], fill=color)
        blob = blob.filter(ImageFilter.GaussianBlur(blur_r))
        img = Image.alpha_composite(img, blob)

    # Clip everything to the rounded square mask
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=255)
    result = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    result.paste(img, mask=mask)

    return result


def main() -> None:
    sizes = [256, 128, 64, 48, 32, 16]
    images = [make_icon(s) for s in sizes]

    images[0].save("icon.png", "PNG")
    print("icon.png saved (256×256)")

    images[0].save(
        "icon.ico",
        format="ICO",
        sizes=[(s, s) for s in sizes],
        append_images=images[1:],
    )
    print("icon.ico saved (multi-size)")


if __name__ == "__main__":
    main()
