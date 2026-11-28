import asyncio, os, subprocess, tempfile
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

app = FastAPI(title="CHIMERA Cloud Voice", version="1.0.0")
CHIMERA_ROOT = Path(os.getenv("CHIMERA_ROOT", "/opt/chimera"))
BIN = Path(os.getenv("CHIMERA_BIN", "/usr/local/bin/chimera"))
RENDER_TIMEOUT = int(os.getenv("RENDER_TIMEOUT", "120"))
MAX_CHARS = int(os.getenv("MAX_CHARS", "300"))
RENDER_GATE = asyncio.Semaphore(1)

class SynthesisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    voice: str = Field(default="female", pattern="^(male|female|child)$")

@app.get("/")
def root(): return {"service":"CHIMERA Cloud Voice","status":"online","health":"/health","docs":"/docs"}
@app.get("/health")
def health(): return {"status":"ok","engine_available":BIN.is_file(),"engine":"CHIMERA CLI","max_chars":MAX_CHARS}
def render(text: str, voice: str) -> bytes:
    if not BIN.is_file(): raise HTTPException(503, "CHIMERA engine is not installed")
    with tempfile.TemporaryDirectory(prefix="chimera-cloud-") as tmp:
        prefix=Path(tmp)/"voice"
        try:
            result=subprocess.run([str(BIN),"render","text",str(prefix),text,voice],cwd=str(CHIMERA_ROOT),capture_output=True,text=True,timeout=RENDER_TIMEOUT,check=False)
        except subprocess.TimeoutExpired as exc: raise HTTPException(504,"Voice render timed out") from exc
        if result.returncode: raise HTTPException(502,(result.stderr or result.stdout or "CHIMERA render failed").strip()[-1000:])
        wav=prefix.with_suffix(".wav")
        if not wav.is_file(): raise HTTPException(502,"CHIMERA did not create a WAV file")
        data=wav.read_bytes()
        if len(data)<44 or data[:4]!=b"RIFF" or data[8:12]!=b"WAVE": raise HTTPException(502,"Invalid WAV output")
        return data
@app.post("/synthesize")
async def synthesize(req: SynthesisRequest):
    text=req.text.strip()
    if not text: raise HTTPException(422,"Text cannot be blank")
    if len(text)>MAX_CHARS: raise HTTPException(413,f"Text limit is {MAX_CHARS} characters")
    async with RENDER_GATE: audio=await asyncio.to_thread(render,text,req.voice)
    return Response(audio,media_type="audio/wav",headers={"Content-Disposition":'attachment; filename="chimera.wav"',"Cache-Control":"no-store"})
