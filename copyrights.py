import requests
from PIL import Image
from PIL.ExifTags import TAGS
import exifread
from io import BytesIO
import time

# Optional IPTC support
try:
    from iptcinfo3 import IPTCInfo
    IPTC_AVAILABLE = True
except ImportError:
    IPTC_AVAILABLE = False

# Comprehensive copyright-related tag names (case-insensitive)
COPYRIGHT_TAGS = {
    # Basic copyright
    'copyright', 'copyrightnotice', 'rights', 'dc:rights', 'xmprights:marked',
    'copyright flag', 'copyrightstatus',

    # Creator/author fields
    'artist', 'creator', 'dc:creator', 'image creator', 'original creator',
    'by-line', 'photographer', 'author', 'owner', 'camera owner',
    'owner name', 'camera owner name',

    # Contributor fields
    'contributor', 'dc:contributor', 'contributors',

    # Publisher/source fields
    'publisher', 'dc:publisher', 'source', 'dc:source', 'credit',
    'credit line', 'provider', 'supplier',

    # Rights statements
    'rights usage terms', 'usage terms', 'xmprights:usageterms',
    'web statement of rights', 'xmprights:webstatement',
    'licensor', 'copyright owner', 'plus:copyrightowner', 'plus:licensor',

    # Legal/permissions
    'data mining', 'other constraints', 'plus:datamining',
    'digital source type', 'ai training',

    # Legacy fields
    'by-line title', 'contact', 'credit', 'source',
    'original transmission reference', 'special instructions'
}

def get_copyright_info(image_url):
    """
    Downloads an image from a URL and extracts only copyright-related metadata
    from all available sources (EXIF, IPTC). Returns a dictionary with the URL,
    any copyright fields found, and an optional error message.
    """
    result = {
        'url': image_url,
        'copyright': {},
        'error': None
    }

    try:
        # Download image
        response = requests.get(image_url, timeout=10)
        response.raise_for_status()
        img_data = BytesIO(response.content)

        # --- EXIF via Pillow ---
        with Image.open(img_data) as img:
            exif = img.getexif()
            if exif:
                for tag_id, value in exif.items():
                    tag = TAGS.get(tag_id, tag_id)
                    # Decode bytes if needed
                    if isinstance(value, bytes):
                        try:
                            value = value.decode('utf-8', errors='replace')
                        except:
                            value = str(value)
                    # Check if this tag is copyright-related
                    if tag.lower() in COPYRIGHT_TAGS:
                        result['copyright'][f"EXIF_Pillow_{tag}"] = value

        # --- EXIF via exifread (more detailed) ---
        img_data.seek(0)
        tags = exifread.process_file(img_data, details=True)
        for tag, value in tags.items():
            str_value = str(value)
            # Check if this tag is copyright-related
            if tag.lower() in COPYRIGHT_TAGS:
                result['copyright'][f"EXIF_Raw_{tag}"] = str_value

        # --- IPTC via iptcinfo3 ---
        if IPTC_AVAILABLE:
            try:
                img_data.seek(0)
                info = IPTCInfo(img_data)
                if info.data:
                    for key, value in info.data.items():
                        # Get human-readable name
                        try:
                            key_name = IPTCInfo.get_key_name(key) or str(key)
                        except:
                            key_name = str(key)
                        # Decode bytes if needed
                        if isinstance(value, bytes):
                            try:
                                value = value.decode('utf-8', errors='replace')
                            except:
                                value = str(value)
                        # Check if this IPTC field is copyright-related
                        if key_name.lower() in COPYRIGHT_TAGS:
                            result['copyright'][f"IPTC_{key_name}"] = value
            except Exception as e:
                # Optionally log IPTC error but don't fail whole entry
                pass

        # --- XMP extraction placeholder ---
        # XMP (used by Adobe) often contains rich copyright info but requires
        # external tools like ExifTool. If you need XMP, consider integrating
        # ExifTool or using the python-xmp-toolkit library.

    except requests.exceptions.RequestException as e:
        result['error'] = f"Download failed: {e}"
    except Exception as e:
        result['error'] = f"Processing failed: {e}"

    return result

def format_copyright_for_file(copyright_data):
    """Convert copyright data dictionary into a readable string block."""
    lines = []
    lines.append(f"URL: {copyright_data['url']}")

    if copyright_data['error']:
        lines.append(f"ERROR: {copyright_data['error']}")
    elif copyright_data['copyright']:
        lines.append("COPYRIGHT INFO:")
        # Sort keys for consistent output
        for k in sorted(copyright_data['copyright'].keys()):
            v = copyright_data['copyright'][k]
            lines.append(f"  {k}: {v}")
    else:
        lines.append("No copyright information found.")

    return "\n".join(lines) + "\n" + "-"*50 + "\n"

def main():
    input_file = "image_urls.txt"
    output_file = "image_metadata.txt"  # Contains only copyright info
    delay = 1  # seconds between requests

    # Read URLs
    try:
        with open(input_file, 'r') as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Error: {input_file} not found.")
        return

    print(f"Found {len(urls)} URLs to process.")

    with open(output_file, 'w', encoding='utf-8') as out_f:
        for i, url in enumerate(urls, 1):
            print(f"Processing [{i}/{len(urls)}]: {url}")
            copyright_data = get_copyright_info(url)
            out_f.write(format_copyright_for_file(copyright_data))
            out_f.flush()
            if i < len(urls):
                time.sleep(delay)

    print(f"Done. Results written to {output_file}")

if __name__ == "__main__":
    main()