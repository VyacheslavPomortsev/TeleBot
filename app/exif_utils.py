import aiohttp
from io import BytesIO
from PIL import Image, ExifTags
from datetime import datetime, timezone
from typing import Tuple, Dict, Any, List

EXIF_TAGS = {v: k for k, v in ExifTags.TAGS.items()}
GPS_TAGS = ExifTags.GPSTAGS

async def fetch_image_bytes(url: str) -> bytes:
    async with aiohttp.ClientSession() as s:
        async with s.get(url, timeout=20) as r:
            r.raise_for_status()
            return await r.read()

def _to_deg(value):
    try:
        d = float(value[0][0]) / float(value[0][1])
        m = float(value[1][0]) / float(value[1][1])
        s = float(value[2][0]) / float(value[2][1])
        return d + (m/60.0) + (s/3600.0)
    except Exception:
        return None

def parse_exif(img: Image.Image) -> Dict[str, Any]:
    exif_raw = img.getexif()
    out: Dict[str, Any] = {}
    if not exif_raw:
        return out
    for tag_id, val in exif_raw.items():
        name = ExifTags.TAGS.get(tag_id, tag_id)
        out[name] = val
    gpsinfo = out.get("GPSInfo")
    if isinstance(gpsinfo, dict):
        gps: Dict[str, Any] = {}
        for k, v in gpsinfo.items():
            gps_name = GPS_TAGS.get(k, k)
            gps[gps_name] = v
        out["GPSInfo"] = gps
        lat = _to_deg(gps.get("GPSLatitude"))
        lon = _to_deg(gps.get("GPSLongitude"))
        if lat and lon:
            if gps.get("GPSLatitudeRef") == "S":
                lat = -lat
            if gps.get("GPSLongitudeRef") == "W":
                lon = -lon
            out["GPS"] = {"lat": lat, "lon": lon}
    return out

def exif_anticheat(img: Image.Image, exif: Dict[str, Any], *, require_today: bool=False, deadline_utc: str|None=None) -> Tuple[List[str], Dict[str, Any]]:
    signals: List[str] = []
    w, h = img.size
    meta = {"width": w, "height": h}
    if min(w, h) < 640:
        signals.append("low_resolution")

    sw = exif.get("Software", "") or ""
    if any(k in str(sw).lower() for k in ["midjourney","stable diffusion","leonardo","dalle","ideogram"]):
        signals.append("generator_software")
    if "shutterstock" in str(sw).lower() or "adobe stock" in str(sw).lower():
        signals.append("stock_software")

    dto = exif.get("DateTimeOriginal") or exif.get("DateTime")
    meta["DateTimeOriginal"] = dto
    if isinstance(dto, str):
        try:
            dt = datetime.strptime(dto, "%Y:%m:%d %H:%M:%S").replace(tzinfo=timezone.utc)
            now = datetime.now(timezone.utc)
            if require_today and (now.date() != dt.date()):
                signals.append("old_capture_date")
            if deadline_utc:
                try:
                    dl = datetime.fromisoformat(deadline_utc.replace("Z","+00:00"))
                    if dt > dl:
                        signals.append("captured_after_deadline")
                except Exception:
                    pass
        except Exception:
            signals.append("exif_datetime_unparsable")
    else:
        if require_today:
            signals.append("no_exif_datetime")

    return signals, meta
