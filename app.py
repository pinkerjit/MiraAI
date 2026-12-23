import os
from dotenv import load_dotenv
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
KOKORO_URL = os.getenv("KOKORO_URL", "http://localhost:7860")

app = FastAPI(title="Mira AI Voice Assistant")

class ChatRequest(BaseModel):
    messages: list[dict] = Field(min_length=1)
    language: str = "auto"

class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    voice: str = "af_heart"

@app.get("/api/health")
async def health():
    result = {"app": "ok", "ollama": "unavailable", "tts": "unavailable", "model": OLLAMA_MODEL}
    async with httpx.AsyncClient(timeout=4) as client:
        try:
            r = await client.get(f"{OLLAMA_URL}/api/tags")
            r.raise_for_status()
            result["ollama"] = "connected"
            result["model_available"] = any(m.get("name", "").startswith(OLLAMA_MODEL) for m in r.json().get("models", []))
        except Exception:
            pass
        try:
            r = await client.get(f"{KOKORO_URL}/health/ready")
            result["tts"] = "connected" if r.is_success else "unavailable"
        except Exception:
            try:
                r = await client.get(f"{KOKORO_URL}/tts/status")
                result["tts"] = "connected" if r.is_success else "unavailable"
            except Exception:
                pass
    return result

@app.post("/api/chat")
async def chat(payload: ChatRequest):
    system = (
        "You are Mira, a warm, natural, helpful multilingual voice assistant. "
        "Reply in the same language the user uses unless they request another language. "
        "Be conversational and clear. Keep spoken answers concise unless detail is requested. "
        "Do not claim to perform actions you cannot perform."
    )
    messages = [{"role": "system", "content": system}]
    for item in payload.messages[-24:]:
        role = item.get("role")
        content = item.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content[:12000]})
    if payload.language != "auto":
        messages[0]["content"] += f" The preferred response language is {payload.language}."
    try:
        async with httpx.AsyncClient(timeout=180) as client:
            response = await client.post(
                f"{OLLAMA_URL}/api/chat",
                json={"model": OLLAMA_MODEL, "messages": messages, "stream": False},
            )
            response.raise_for_status()
            data = response.json()
        answer = data.get("message", {}).get("content", "").strip()
        if not answer:
            raise HTTPException(502, "The model returned an empty response.")
        return {"reply": answer, "model": OLLAMA_MODEL}
    except httpx.ConnectError:
        raise HTTPException(503, "Ollama is not running. Start Ollama and download the model.")
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"Ollama error: {e.response.text[:500]}")
    except httpx.TimeoutException:
        raise HTTPException(504, "The model took too long to respond. Try a smaller model.")

@app.post("/api/tts")
async def tts(payload: TTSRequest):
    try:
        async with httpx.AsyncClient(timeout=180) as client:
            response = await client.post(
                f"{KOKORO_URL}/tts/generate",
                json={"text": payload.text, "voice": payload.voice, "output_format": "mp3"},
            )
            response.raise_for_status()
        return Response(content=response.content, media_type="audio/mpeg")
    except httpx.ConnectError:
        raise HTTPException(503, "Kokoro TTS is not running. Start the Kokoro Docker container.")
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"Kokoro TTS error: {e.response.text[:400]}")
    except httpx.TimeoutException:
        raise HTTPException(504, "Speech generation timed out.")

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def home():
    return FileResponse("static/index.html")
