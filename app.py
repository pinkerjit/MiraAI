import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

app = FastAPI(title="Mira AI", version="2.0.0")


class Message(BaseModel):
    role: str
    content: str = Field(min_length=1, max_length=12000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=40)
    language: str = "auto"


@app.get("/api/health")
async def health():
    return {
        "app": "ok",
        "provider": "Gemini",
        "configured": bool(GEMINI_API_KEY),
        "model": GEMINI_MODEL,
    }


@app.post("/api/chat")
async def chat(payload: ChatRequest):
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Mira is not connected yet. Add GEMINI_API_KEY to the server environment."
        )

    system_instruction = (
        "You are Mira, a warm, thoughtful, natural multilingual personal AI assistant. "
        "Reply in the language the user uses unless they ask for another language. "
        "Be helpful, clear and conversational. Keep voice-friendly answers concise unless "
        "the user asks for detail. Never claim to have performed an action you cannot perform."
    )
    if payload.language != "auto":
        system_instruction += f" The user's preferred response language is {payload.language}."

    contents = []
    for message in payload.messages[-30:]:
        role = "user" if message.role == "user" else "model"
        contents.append({"role": role, "parts": [{"text": message.content}]})

    body = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.7,
            "topP": 0.9,
            "maxOutputTokens": 2048
        }
    }

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                GEMINI_URL,
                params={"key": GEMINI_API_KEY},
                json=body
            )
        if response.status_code == 400:
            raise HTTPException(400, "Gemini could not process that request. Please try rephrasing it.")
        if response.status_code == 401 or response.status_code == 403:
            raise HTTPException(502, "Gemini rejected the API key. Check GEMINI_API_KEY in the server settings.")
        if response.status_code == 429:
            raise HTTPException(429, "Gemini rate limit reached. Please wait a moment and try again.")
        response.raise_for_status()
        data = response.json()
        candidates = data.get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        answer = "".join(part.get("text", "") for part in parts).strip()
        if not answer:
            raise HTTPException(502, "Gemini returned an empty response. Please try again.")
        return {"reply": answer, "model": GEMINI_MODEL, "provider": "Gemini"}
    except HTTPException:
        raise
    except httpx.TimeoutException:
        raise HTTPException(504, "Mira took too long to respond. Please try again.")
    except httpx.HTTPStatusError:
        raise HTTPException(502, "The Gemini service returned an error. Please try again later.")
    except httpx.RequestError:
        raise HTTPException(502, "Mira could not reach Gemini. Check the server's internet connection.")


app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/")
async def home():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/manifest.webmanifest")
async def manifest():
    return FileResponse(BASE_DIR / "static" / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
async def service_worker():
    return FileResponse(BASE_DIR / "static" / "sw.js", media_type="application/javascript")
