from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError
from typing import List, Dict, Any
import json, re, os

from app.exif_utils import fetch_image_bytes, parse_exif, exif_anticheat
from io import BytesIO
from PIL import Image

app = FastAPI(title="Photo-Task AI Validator")

# ---------- Schemas ----------
class Check(BaseModel):
    pass_: bool = Field(alias="pass")
    notes: str

class Debug(BaseModel):
    task_key_elements: List[str]
    detected_elements: List[str]
    suspected_cheat_signals: List[str]

class Verdict(BaseModel):
    pass_: bool = Field(alias="pass")
    score: float
    decision: str
    reasons: List[str]
    checks: Dict[str, Check]
    hints: List[str]
    debug: Debug

SYSTEM_PROMPT = open(os.path.join(os.path.dirname(__file__), "..", "system_prompt_ru.txt"), "r", encoding="utf-8").read()

def extract_json(text: str) -> str:
    candidates = re.findall(r"\{[\s\S]*\}", text)
    if not candidates:
        raise ValueError("No JSON found")
    candidates.sort(key=len, reverse=True)
    return candidates[0]

# ---------- Provider calls ----------
PROVIDER = os.getenv("PROVIDER", "openai").lower()

async def call_model(task_payload: dict) -> str:
    if PROVIDER == "anthropic":
        from anthropic import Anthropic
        client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        resp = client.messages.create(
            model=os.getenv("MODEL", "claude-3-opus-20240229"),
            temperature=0,
            max_tokens=1200,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": json.dumps(task_payload, ensure_ascii=False)}],
        )
        for block in resp.content:
            if getattr(block, "type", None) == "text":
                return block.text
        return "{}"
    else:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        completion = client.chat.completions.create(
            model=os.getenv("MODEL", "gpt-4o-mini"),
            temperature=0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(task_payload, ensure_ascii=False)},
            ],
        )
        return completion.choices[0].message.content or "{}"

# ---------- Endpoint ----------
@app.post("/validate", response_model=Verdict)
async def validate(payload: Dict[str, Any]):
    # 0) EXIF best-effort
    exif_signals, exif_meta = [], {}
    try:
        up = payload.get("user_photo")
        if isinstance(up, str) and up.startswith(("http://", "https://")):
            img_bytes = await fetch_image_bytes(up)
            img = Image.open(BytesIO(img_bytes))
            exif = parse_exif(img)
            context = payload.get("context") or {}
            require_today = any(x in (context.get("extra_rules") or []) for x in ["сегодня", "today"])
            exif_signals, img_meta = exif_anticheat(img, exif, require_today=require_today, deadline_utc=context.get("deadline_utc"))
            exif_meta = {**img_meta, "exif": {k: v for k, v in exif.items() if k in ("DateTimeOriginal","Software","Make","Model","GPS","GPSInfo")}}
    except Exception as e:
        exif_signals = ["exif_processing_error"]
        exif_meta = {"error": str(e)}

    # 1) Call model
    raw = await call_model(payload)

    # 2) Robust JSON parse
    for attempt in range(2):
        try:
            j = json.loads(raw); break
        except json.JSONDecodeError:
            try:
                j = json.loads(extract_json(raw)); break
            except Exception as e:
                if attempt == 0:
                    raw = re.sub(r"```[\s\S]*?```", "", raw).strip()
                else:
                    raise HTTPException(status_code=500, detail=f"Invalid JSON from model: {e}")

    # 3) Pydantic validation
    try:
        verdict = Verdict.model_validate(j)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=f"Schema validation failed: {e}")

    # 4) Anti-cheat merge with EXIF signals
    if exif_signals:
        severe = any(s in exif_signals for s in ["generator_software","stock_software","low_resolution","captured_after_deadline"])
        if severe:
            as_dict = verdict.model_dump(by_alias=True)
            as_dict["checks"]["anti_cheat"]["pass"] = False
            note = as_dict["checks"]["anti_cheat"].get("notes","")
            as_dict["checks"]["anti_cheat"]["notes"] = (note + "; " if note else "") + ", ".join(exif_signals)
            reasons = (as_dict.get("reasons") or []) + [f"EXIF/метаданные: {', '.join(exif_signals)}"]
            as_dict["reasons"] = list(dict.fromkeys(reasons))
            as_dict["decision"] = "reject"
            as_dict["pass"] = False
            as_dict["debug"]["suspected_cheat_signals"] = list(dict.fromkeys((as_dict["debug"].get("suspected_cheat_signals") or []) + exif_signals))
            verdict = Verdict.model_validate(as_dict)

    # 5) Score threshold
    if verdict.decision == "approve" and verdict.score < 0.75:
        as_dict = verdict.model_dump(by_alias=True)
        as_dict["decision"] = "reject"
        as_dict["pass"] = False
        verdict = Verdict.model_validate(as_dict)

    # 6) Attach exif_meta to debug (non-strict; consumers can ignore)
    v = verdict.model_dump(by_alias=True)
    v["debug"]["exif_meta"] = exif_meta
    return Verdict.model_validate(v)
