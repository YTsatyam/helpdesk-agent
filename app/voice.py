"""Voice: speech -> text (Gemini) and text -> speech (edge-tts, no key needed)."""
import asyncio
import edge_tts
from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL


def transcribe(audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
    client = genai.Client(api_key=GEMINI_API_KEY)
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[
            types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
            "Transcribe this audio exactly. Output only the transcript.",
        ],
    )
    return resp.text.strip()


def speak(text: str, out_path: str = "reply.mp3") -> str:
    asyncio.run(edge_tts.Communicate(text, "en-IN-NeerjaNeural").save(out_path))
    return out_path
