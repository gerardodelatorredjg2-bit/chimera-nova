import asyncio, os, subprocess, tempfile, zipfile
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

app = FastAPI(title="CHIMERA Cloud Voice", version="1.1.0")
CHIMERA_ROOT = Path(os.getenv("CHIMERA_ROOT", "/opt/chimera"))
BIN = Path(os.getenv("CHIMERA_BIN", "/usr/local/bin/chimera"))
RENDER_TIMEOUT = int(os.getenv("RENDER_TIMEOUT", "180"))
MAX_CHARS = int(os.getenv("MAX_CHARS", "300"))
RENDER_GATE = asyncio.Semaphore(1)
BODIES = {"male", "female", "child"}
CREATURES = {"songbird", "seal", "alligator", "elephant"}

class SynthesisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    voice: str = Field(default="female", pattern="^(male|female|child)$")

class RenderRequest(BaseModel):
    voice: str = Field(default="female", pattern="^(male|female|child)$")

class BeatboxRequest(RenderRequest):
    preset: str = Field(default="Boots and cats", min_length=1, max_length=80)

class CreatureRequest(BaseModel):
    creature: str = Field(default="songbird", pattern="^(songbird|seal|alligator|elephant)$")

@app.get("/")
def root():
    return {"service":"CHIMERA Cloud Voice","status":"online","health":"/health","docs":"/docs"}

@app.get("/health")
def health():
    return {"status":"ok","engine_available":BIN.is_file(),"engine":"CHIMERA CLI","max_chars":MAX_CHARS,
            "features":["speak","sing","beatbox","bestiary"]}

@app.get("/catalog")
def catalog():
    return {"modes":["play","speak","sing","beatbox","bestiary"],
            "voices":sorted(BODIES),
            "creatures":[{"id":"songbird","name":"Songbird"},{"id":"seal","name":"Seal"},
                         {"id":"alligator","name":"Alligator"},{"id":"elephant","name":"Elephant"}]}

def run_cli(args: list[str], cwd: Path):
    if not BIN.is_file():
        raise HTTPException(503, "CHIMERA engine is not installed")
    try:
        result=subprocess.run([str(BIN), *args], cwd=str(cwd), capture_output=True,
                              text=True, timeout=RENDER_TIMEOUT, check=False)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, "CHIMERA render timed out") from exc
    if result.returncode:
        raise HTTPException(502, (result.stderr or result.stdout or "CHIMERA render failed").strip()[-1000:])
    return result.stdout

def valid_wav(path: Path) -> bytes:
    if not path.is_file():
        raise HTTPException(502, "CHIMERA did not create the expected WAV file")
    data=path.read_bytes()
    if len(data)<44 or data[:4]!=b"RIFF" or data[8:12]!=b"WAVE":
        raise HTTPException(502, "Invalid WAV output")
    return data

def zip_folder(folder: Path) -> bytes:
    from io import BytesIO
    stream=BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in folder.rglob("*.wav"):
            archive.write(path, path.relative_to(folder))
    data=stream.getvalue()
    if not data:
        raise HTTPException(502, "CHIMERA created no audio files")
    return data

@app.post("/synthesize")
async def synthesize(req: SynthesisRequest):
    phrase=req.text.strip()
    if not phrase:
        raise HTTPException(422, "Text cannot be blank")
    if len(phrase)>MAX_CHARS:
        raise HTTPException(413, f"Text limit is {MAX_CHARS} characters")
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-cloud-") as tmp:
            folder=Path(tmp)
            await asyncio.to_thread(run_cli, ["render","text",str(folder/"voice"),phrase,req.voice], CHIMERA_ROOT)
            audio=await asyncio.to_thread(valid_wav, folder/"voice.wav")
    return Response(audio, media_type="audio/wav", headers={"Content-Disposition":'attachment; filename="chimera.wav"',"Cache-Control":"no-store"})

@app.post("/render/sing")
async def render_songs(req: RenderRequest):
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-songs-") as tmp:
            folder=Path(tmp); out=folder/"songs"; out.mkdir()
            await asyncio.to_thread(run_cli, ["render","song",str(out),req.voice], CHIMERA_ROOT)
            archive=await asyncio.to_thread(zip_folder, folder)
    return Response(archive, media_type="application/zip",
                    headers={"Content-Disposition":'attachment; filename="chimera-songs.zip"',"Cache-Control":"no-store"})

@app.post("/render/beatbox")
async def render_beatbox(req: BeatboxRequest):
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-beatbox-") as tmp:
            folder=Path(tmp); out=folder/"beatbox"; out.mkdir()
            await asyncio.to_thread(run_cli, ["render","beatbox",str(out),req.preset,req.voice], CHIMERA_ROOT)
            archive=await asyncio.to_thread(zip_folder, folder)
    return Response(archive, media_type="application/zip",
                    headers={"Content-Disposition":'attachment; filename="chimera-beatbox.zip"',"Cache-Control":"no-store"})

@app.post("/render/creature")
async def render_creature(req: CreatureRequest):
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-creature-") as tmp:
            folder=Path(tmp); out=folder/"creatures"; out.mkdir()
            await asyncio.to_thread(run_cli, ["render","creature",req.creature,str(out)], CHIMERA_ROOT)
            audio=await asyncio.to_thread(valid_wav, out/f"{req.creature}.wav")
    return Response(audio, media_type="audio/wav",
                    headers={"Content-Disposition":f'attachment; filename="{req.creature}.wav"',"Cache-Control":"no-store"})
