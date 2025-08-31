from typing import Dict, Any, List

def heuristic_anticheat(file_meta: Dict[str, Any]) -> List[str]:
    signals = []
    mime = file_meta.get("mime", "")
    if not str(mime).startswith("image/"):
        signals.append("non_image_mime")
    w, h = file_meta.get("width", 0), file_meta.get("height", 0)
    if min(w, h) < 640:
        signals.append("low_resolution")
    if file_meta.get("exif_watermark", False):
        signals.append("watermark_exif")
    return signals
