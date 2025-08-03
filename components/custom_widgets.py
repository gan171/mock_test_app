from PIL import Image, ImageDraw, ImageFilter


def create_circular_image(image_path, size):
    try:
        img = Image.open(image_path).convert("RGBA")
        img = img.resize((size, size), Image.Resampling.LANCZOS)

        mask = Image.new('L', (size, size), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, size, size), fill=255)

        img.putalpha(mask)
        return img
    except FileNotFoundError:
        return None


def create_glass_effect_image(source_image, box, radius=20):
    """Crops a part of the source image, blurs it, and darkens it to create a glass effect."""
    # Crop the area from the source wallpaper
    cropped_image = source_image.crop(box)

    # Apply a blur filter
    blurred_image = cropped_image.filter(ImageFilter.GaussianBlur(5))

    # Create a semi-transparent dark overlay
    overlay = Image.new('RGBA', blurred_image.size, (0, 0, 0, 100))  # Black with ~40% opacity

    # Combine the blurred image with the dark overlay
    glass_image = Image.alpha_composite(blurred_image.convert('RGBA'), overlay)

    # Create a rounded rectangle mask
    mask = Image.new('L', glass_image.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0) + glass_image.size, radius=radius, fill=255)

    # Put the mask on the image
    glass_image.putalpha(mask)

    return glass_image
