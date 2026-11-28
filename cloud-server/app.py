import asyncio
import json
import math
import os
import re
import subprocess
import tempfile
import time
import uuid
from typing import Any
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

app = FastAPI(title="CHIMERA Cloud Voice", version="1.3.0")
RENDER_RESULTS: dict[str, dict[str, Any]] = {}
RESULT_TTL_SECONDS = 900
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

CHIMERA_ROOT = Path(os.getenv("CHIMERA_ROOT", "/opt/chimera"))
BIN = Path(os.getenv("CHIMERA_BIN", "/usr/local/bin/chimera"))
RENDER_TIMEOUT = int(os.getenv("RENDER_TIMEOUT", "300"))
MAX_CHARS = int(os.getenv("MAX_CHARS", "5000"))
RENDER_GATE = asyncio.Semaphore(1)
BODIES = {"male", "female", "child"}
CREATURES = {"songbird", "seal", "alligator", "elephant"}
VOWELS = {"i", "e", "ɛ", "æ", "ɑ", "ɔ", "o", "u", "ʌ", "ɝ"}


class SynthesisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    voice: str = Field(default="female", pattern="^(male|female|child)$")
    lang: str = Field(default="en", pattern="^(en|tr)$")
    ipa: bool = False


class SingRequest(BaseModel):
    lyrics: str = Field(min_length=1, max_length=5000)
    voice: str = Field(default="female", pattern="^(male|female|child)$")
    lang: str = Field(default="en", pattern="^(en|tr)$")
    bpm: int = Field(default=110, ge=60, le=240)


class RenderRequest(BaseModel):
    voice: str = Field(default="female", pattern="^(male|female|child)$")


class BeatboxRequest(RenderRequest):
    preset: str = Field(default="Boots and cats", min_length=1, max_length=80)
    bpm: int = Field(default=110, ge=60, le=240)


class CreatureRequest(BaseModel):
    creature: str = Field(default="songbird", pattern="^(songbird|seal|alligator|elephant)$")


class PlayRequest(RenderRequest):
    vowel: str = Field(default="ɑ", pattern="^(i|e|ɛ|æ|ɑ|ɔ|o|u|ʌ|ɝ)$")


class MelodyConfigRequest(BaseModel):
    name: str = Field(default="Untitled melody", max_length=100)
    lyrics: str = Field(min_length=1, max_length=5000)
    voice: str = Field(default="female", pattern="^(male|female|child)$")
    lang: str = Field(default="en", pattern="^(en|tr)$")
    bpm: int = Field(default=110, ge=60, le=240)
    vibrato: float = Field(default=35, ge=0, le=120)
    t0: float = Field(default=0.3, ge=0, le=5)
    notes: list[Any] = Field(min_length=1, max_length=500)


class NoteRequest(RenderRequest):
    midi: int = Field(ge=24, le=96)
    velocity: int = Field(default=96, ge=1, le=127)


class IpaRequest(RenderRequest):
    ipa: str = Field(min_length=1, max_length=2000)


@app.get("/")
def root():
    return {"service": "CHIMERA Cloud Voice", "status": "online", "health": "/health", "docs": "/docs"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "engine_available": BIN.is_file(),
        "engine": "CHIMERA CLI",
        "max_chars": MAX_CHARS,
        "features": ["play", "speak", "sing", "melody_configs", "beatbox", "bestiary", "cloud_keyboard", "articulator_tracks"],
    }


@app.get("/catalog")
def catalog():
    return {
        "modes": ["play", "speak", "sing", "beatbox", "bestiary"],
        "voices": sorted(BODIES),
        "creatures": [
            {"id": "songbird", "name": "Songbird"},
            {"id": "seal", "name": "Seal"},
            {"id": "alligator", "name": "Alligator"},
            {"id": "elephant", "name": "Elephant"},
        ],
        "vowels": sorted(VOWELS),
    }


def run_cli(args: list[str], cwd: Path):
    if not BIN.is_file():
        raise HTTPException(503, "CHIMERA engine is not installed")
    try:
        result = subprocess.run(
            [str(BIN), *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=RENDER_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, "CHIMERA render timed out") from exc
    if result.returncode:
        raise HTTPException(502, (result.stderr or result.stdout or "CHIMERA render failed").strip()[-1000:])
    return result.stdout


def compress_wav(path: Path) -> Path:
    """Convert PCM WAV to compact OGG Vorbis while preserving sample rate/channels."""
    if not path.is_file():
        raise HTTPException(502, "CHIMERA did not create the expected WAV file")
    output = path.with_suffix(".ogg")
    try:
        result = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
                "-vn", "-c:a", "libvorbis", "-q:a", "4", str(output),
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except FileNotFoundError as exc:
        raise HTTPException(503, "Audio compression is unavailable on the server") from exc
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, "Audio compression timed out") from exc
    if result.returncode != 0 or not output.is_file():
        raise HTTPException(502, (result.stderr or "Could not compress audio").strip()[-500:])
    path.unlink(missing_ok=True)
    return output


def valid_ogg(path: Path) -> bytes:
    if not path.is_file():
        raise HTTPException(502, "CHIMERA did not create the expected compressed audio")
    data = path.read_bytes()
    if len(data) < 32 or data[:4] != b"OggS":
        raise HTTPException(502, "Invalid OGG output")
    return data


def audio_response(data: bytes, filename: str) -> Response:
    return Response(
        data,
        media_type="audio/ogg",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


async def render_audio(args: list[str], stem: Path, filename: str) -> Response:
    await asyncio.to_thread(run_cli, args, CHIMERA_ROOT)
    ogg = await asyncio.to_thread(compress_wav, stem.with_suffix(".wav"))
    data = await asyncio.to_thread(valid_ogg, ogg)
    return audio_response(data, filename)


@app.post("/synthesize")
async def synthesize(req: SynthesisRequest):
    phrase = req.text.strip()
    if not phrase:
        raise HTTPException(422, "Text cannot be blank")
    if len(phrase) > MAX_CHARS:
        raise HTTPException(413, f"Text limit is {MAX_CHARS} characters")
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-cloud-") as tmp:
            stem = Path(tmp) / "voice"
            if req.ipa:
                args = ["render", "speech", str(stem), phrase, req.voice]
            elif req.lang == "tr":
                args = ["render", "turkish", str(stem), phrase, req.voice]
            else:
                args = ["render", "text", str(stem), phrase, req.voice]
            await asyncio.to_thread(run_cli, args, CHIMERA_ROOT)
            ogg = await asyncio.to_thread(compress_wav, stem.with_suffix(".wav"))
            audio = await asyncio.to_thread(valid_ogg, ogg)
    return audio_response(audio, "chimera-speech.ogg")


@app.post("/render/ipa")
async def render_ipa(req: IpaRequest):
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-ipa-") as tmp:
            stem = Path(tmp) / "ipa"
            await asyncio.to_thread(
                run_cli, ["render", "speech", str(stem), req.ipa, req.voice], CHIMERA_ROOT
            )
            ogg = await asyncio.to_thread(compress_wav, stem.with_suffix(".wav"))
            audio = await asyncio.to_thread(valid_ogg, ogg)
    return audio_response(audio, "chimera-ipa.ogg")


@app.post("/render/play")
async def render_play(req: PlayRequest):
    phrase = f"ˈ{req.vowel} / ˈ{req.vowel} / ˈ{req.vowel}"
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-play-") as tmp:
            stem = Path(tmp) / "play"
            await asyncio.to_thread(
                run_cli, ["render", "speech", str(stem), phrase, req.voice], CHIMERA_ROOT
            )
            ogg = await asyncio.to_thread(compress_wav, stem.with_suffix(".wav"))
            audio = await asyncio.to_thread(valid_ogg, ogg)
    return audio_response(audio, "chimera-play.ogg")


def clean_render_results() -> None:
    cutoff = time.time() - RESULT_TTL_SECONDS
    for key, value in list(RENDER_RESULTS.items()):
        if value.get("created", 0) < cutoff:
            RENDER_RESULTS.pop(key, None)


def normalize_melody_notes(raw_notes: list[Any]) -> list[list[float]]:
    notes: list[list[float]] = []
    sounding = 0
    for index, item in enumerate(raw_notes):
        try:
            if isinstance(item, dict):
                midi = float(item.get("midi", item.get("pitch", 0)))
                beats = float(item.get("beats", item.get("duration", 1)))
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                midi, beats = float(item[0]), float(item[1])
            else:
                raise ValueError("each note must be [midi, beats] or an object")
        except (TypeError, ValueError) as exc:
            raise HTTPException(422, f"Invalid note {index + 1}: {exc}") from exc
        if not math.isfinite(midi) or not math.isfinite(beats):
            raise HTTPException(422, f"Invalid numeric value in note {index + 1}")
        if midi < 0 or midi > 127:
            raise HTTPException(422, f"Note {index + 1}: MIDI pitch must be 0–127 (0 is a rest)")
        if beats <= 0 or beats > 16:
            raise HTTPException(422, f"Note {index + 1}: duration must be greater than 0 and no more than 16 beats")
        if midi > 0:
            sounding += 1
        notes.append([midi, beats])
    if sounding < 1:
        raise HTTPException(422, "The melody must contain at least one sounding note")
    return notes


async def render_melody_payload(req: MelodyConfigRequest) -> dict[str, Any]:
    lyrics = req.lyrics.strip()
    if not lyrics:
        raise HTTPException(422, "Lyrics cannot be blank")
    notes = normalize_melody_notes(req.notes)
    sounding_count = sum(1 for midi, _ in notes if midi > 0)
    if sounding_count > 350:
        raise HTTPException(413, "A melody can contain at most 350 sounding notes")
    # Validate lyric-to-note alignment before invoking the full synthesis render.
    syllable_text = await asyncio.to_thread(
        run_cli, ["syllables", lyrics, req.lang], CHIMERA_ROOT
    )
    try:
        syllables = json.loads(syllable_text)
    except json.JSONDecodeError as exc:
        raise HTTPException(502, "CHIMERA returned invalid syllable data") from exc
    if not isinstance(syllables, list) or len(syllables) != sounding_count:
        actual = len(syllables) if isinstance(syllables, list) else 0
        message = "This config has " + str(sounding_count) + " sounding notes but the lyrics produce " + str(actual) + " syllables. Match one sounding note to each syllable; rests use MIDI 0."
        raise HTTPException(422, message)

    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-melody-") as tmp:
            folder = Path(tmp)
            input_file = folder / "melody.json"
            stem = folder / "melody"
            artic_file = folder / "articulation.json"
            melody = {
                "bpm": req.bpm,
                "vibrato": req.vibrato,
                "lyrics": lyrics,
                "lang": req.lang,
                "notes": notes,
                "t0": req.t0,
            }
            input_file.write_text(json.dumps(melody, ensure_ascii=False), encoding="utf-8")
            await asyncio.to_thread(
                run_cli,
                ["render", "notes", str(input_file), str(stem), req.voice, "--artic", str(artic_file)],
                CHIMERA_ROOT,
            )
            ogg = await asyncio.to_thread(compress_wav, stem.with_suffix(".wav"))
            audio = await asyncio.to_thread(valid_ogg, ogg)
            if not artic_file.is_file():
                raise HTTPException(502, "CHIMERA did not export synchronized articulator tracks")
            articulation = json.loads(artic_file.read_text(encoding="utf-8"))

    # The renderer records 100 frames/s. 25 frames/s is smooth on a phone
    # and cuts the transferred mouth-animation data to one quarter of its size.
    frames = articulation.get("frames", [])
    reduced = frames[::4]
    if frames and reduced and reduced[-1] != frames[-1]:
        reduced.append(frames[-1])
    articulation["frames"] = reduced
    articulation["rate"] = 25

    clean_render_results()
    result_id = uuid.uuid4().hex
    RENDER_RESULTS[result_id] = {
        "created": time.time(),
        "audio": audio,
        "articulation": articulation,
    }
    duration = sum(beats for _, beats in notes) * 60.0 / req.bpm + 0.7
    return {
        "id": result_id,
        "name": req.name,
        "audio_url": f"/render/result/{result_id}/audio",
        "articulation_url": f"/render/result/{result_id}/articulation",
        "duration": round(duration, 2),
        "articulation_rate": 25,
        "articulator_count": len(articulation.get("keys", [])),
    }


@app.get("/render/result/{result_id}/audio")
def melody_audio(result_id: str):
    clean_render_results()
    result = RENDER_RESULTS.get(result_id)
    if not result:
        raise HTTPException(404, "This rendered melody expired; render it again")
    return audio_response(result["audio"], "chimera-melody.ogg")


@app.get("/render/result/{result_id}/articulation")
def melody_articulation(result_id: str):
    clean_render_results()
    result = RENDER_RESULTS.get(result_id)
    if not result:
        raise HTTPException(404, "This rendered melody expired; render it again")
    return result["articulation"]


@app.post("/render/config")
async def render_config(req: MelodyConfigRequest):
    return await render_melody_payload(req)


@app.post("/render/note")
async def render_note(req: NoteRequest):
    melody = MelodyConfigRequest(
        name="Keyboard note",
        lyrics="la",
        voice=req.voice,
        lang="en",
        bpm=120,
        vibrato=10,
        notes=[[req.midi, 1.0]],
    )
    return await render_melody_payload(melody)


@app.post("/render/sing")
async def render_sing(req: SingRequest):
    lyrics = req.lyrics.strip()
    if not lyrics:
        raise HTTPException(422, "Lyrics cannot be blank")
    syllable_json = await asyncio.to_thread(
        run_cli, ["syllables", lyrics, req.lang], CHIMERA_ROOT
    )
    try:
        syllables = json.loads(syllable_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(502, "CHIMERA returned invalid syllable data") from exc
    if not isinstance(syllables, list) or not syllables:
        raise HTTPException(422, "The lyrics produced no singable syllables")
    if len(syllables) > 350:
        raise HTTPException(413, "Song is too long; limit it to 350 syllables")
    scale = [60, 62, 64, 67, 69, 67, 64, 62]
    notes = [[scale[i % len(scale)], 0.5 if i % 4 in (1, 2) else 1.0] for i in range(len(syllables))]
    melody = MelodyConfigRequest(
        name="CHIMERA generated song",
        lyrics=lyrics,
        voice=req.voice,
        lang=req.lang,
        bpm=req.bpm,
        vibrato=35,
        t0=0.3,
        notes=notes,
    )
    return await render_melody_payload(melody)


@app.post("/render/beatbox")
async def render_beatbox(req: BeatboxRequest):
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-beatbox-") as tmp:
            folder = Path(tmp)
            log = await asyncio.to_thread(
                run_cli,
                ["render", "beatbox", str(folder), req.preset, req.voice, str(req.bpm), "2"],
                CHIMERA_ROOT,
            )
            match = re.search(r"->\s*(.+\.wav)", log)
            if not match:
                raise HTTPException(502, "CHIMERA did not report its beatbox output file")
            wav_path = Path(match.group(1).strip())
            if not wav_path.is_absolute():
                wav_path = CHIMERA_ROOT / wav_path
            ogg = await asyncio.to_thread(compress_wav, wav_path)
            audio = await asyncio.to_thread(valid_ogg, ogg)
    return audio_response(audio, "chimera-beatbox.ogg")


@app.post("/render/creature")
async def render_creature(req: CreatureRequest):
    async with RENDER_GATE:
        with tempfile.TemporaryDirectory(prefix="chimera-creature-") as tmp:
            folder = Path(tmp)
            out = folder / "creatures"
            out.mkdir()
            await asyncio.to_thread(
                run_cli, ["render", "creature", req.creature, str(out)], CHIMERA_ROOT
            )
            ogg = await asyncio.to_thread(compress_wav, out / f"{req.creature}.wav")
            audio = await asyncio.to_thread(valid_ogg, ogg)
    return audio_response(audio, f"{req.creature}.ogg")
