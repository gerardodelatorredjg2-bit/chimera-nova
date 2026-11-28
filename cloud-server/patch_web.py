from pathlib import Path

ROOT = Path("upstream/chimera-vocal-synth/src")

def read(path):
    p = ROOT / path
    if not p.is_file():
        raise SystemExit("Missing upstream file: " + str(p))
    return p, p.read_text(encoding="utf-8")

def replace_once(text, old, new, label):
    if old not in text:
        raise SystemExit("Patch anchor not found: " + label)
    return text.replace(old, new, 1)

def replace_function(text, start, end, replacement, label):
    a = text.find(start)
    b = text.find(end, a + len(start)) if a >= 0 else -1
    if a < 0 or b < 0:
        raise SystemExit("Function boundary not found: " + label)
    return text[:a] + replacement.rstrip() + "\n\n" + text[b:]

def write(path, text):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")

write("ui/cloudAudio.ts", r'''const CLOUD_BASE = "https://geradololiconkpol-ia-telegranm.hf.space";

let activeAudio: HTMLAudioElement | null = null;
let activeUrl: string | null = null;

function announce(active: boolean): void {
  if (typeof window !== "undefined") window.dispatchEvent(new CustomEvent("chimera-cloud-playback", { detail: { active } }));
}

export function cloudVoice(body: { female: number; child: number }): "male" | "female" | "child" {
  if (body.child >= 0.5) return "child";
  if (body.female >= 0.5) return "female";
  return "male";
}

export function stopCloud(): void {
  const audio = activeAudio;
  activeAudio = null;
  if (audio) {
    audio.pause();
    audio.currentTime = 0;
    audio.removeAttribute("src");
    audio.load();
  }
  if (activeUrl) URL.revokeObjectURL(activeUrl);
  activeUrl = null;
  announce(false);
}

export async function playCloud(path: string, payload: Record<string, unknown>): Promise<void> {
  stopCloud();
  const response = await fetch(CLOUD_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
    credentials: "omit",
  });
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(detail || ("Cloud render failed: HTTP " + response.status));
  }
  const blob = await response.blob();
  if (blob.size < 32 || (blob.type && !blob.type.includes("audio"))) {
    throw new Error("The server did not return a valid audio file.");
  }

  const url = URL.createObjectURL(blob);
  const audio = new Audio(url);
  activeAudio = audio;
  activeUrl = url;
  audio.preload = "auto";
  announce(true);

  try {
    const ended = new Promise<void>((resolve, reject) => {
      audio.addEventListener("ended", () => resolve(), { once: true });
      audio.addEventListener("pause", () => resolve(), { once: true });
      audio.addEventListener("error", () => reject(new Error("Audio playback failed.")), { once: true });
    });
    await audio.play();
    await ended;
  } finally {
    if (activeAudio === audio) activeAudio = null;
    if (activeUrl === url) activeUrl = null;
    URL.revokeObjectURL(url);
    announce(false);
  }
}
''')

# Speak: remote text/IPA rendering only; leave the upstream anatomy and analysis UI intact.
p, s = read("ui/components/SpeakPanel.tsx")
s = replace_once(s,
    'import { inPlugin } from "../../audio/pluginBridge.ts";',
    'import { inPlugin } from "../../audio/pluginBridge.ts";\nimport { cloudVoice, playCloud, stopCloud } from "../cloudAudio.ts";',
    "Speak cloud import")
s = replace_once(s,
    'import { speakText, speakPhrases, stopSpeaking, onPlan, currentPlan, spokenWordNow, speakingNow, useSpeech } from "../speech.ts";',
    'import { onPlan, currentPlan, spokenWordNow, speakingNow, useSpeech } from "../speech.ts";',
    "Speak local speech imports")
s = replace_once(s,
    'import { tokenizeIpa, type Lang } from "../../wasm/engine.ts";',
    'import type { Lang } from "../../wasm/engine.ts";',
    "Speak IPA tokenizer import")
s = replace_once(s, '  const start = useStore((s) => s.start);\n', '', "Speak local startup")
s = replace_once(s, '  const [busy, setBusy] = useState(false);\n', '  const [cloudPlaying, setCloudPlaying] = useState(false);\n', "Speak cloud state")
s = replace_once(s, '  const speaking = useSpeaking();\n', '  const speaking = useSpeaking() || cloudPlaying;\n', "Speak cloud playing indicator")
s = replace_function(s, '  const speak = async () => {', '  // another language reads the words:',
r'''  const speak = async () => {
    if (inPlugin) return engine.pluginSpeak();
    if (cloudPlaying) {
      stopCloud();
      setCloudPlaying(false);
      return;
    }
    setCloudPlaying(true);
    try {
      await playCloud("/synthesize", {
        text,
        voice: cloudVoice(body),
        lang,
        ipa,
        rate,
      });
    } catch (error) {
      console.error("CHIMERA cloud speech:", error);
      setCloudPlaying(false);
    } finally {
      setCloudPlaying(false);
    }
  };

  const pad = async (c: string) => {
    if (inPlugin) return engine.pluginSayIpa("ˈ" + vowel + c + vowel);
    try {
      await playCloud("/render/ipa", {
        ipa: "ˈ" + vowel + c + vowel,
        voice: cloudVoice(body),
      });
    } catch (error) {
      console.error("CHIMERA cloud IPA:", error);
    }
  };

  const press = () => {
    if (speaking) {
      stopCloud();
      setCloudPlaying(false);
    } else {
      void speak();
    }
  };
''',
"Speak remote synthesis")
s = replace_once(s,
    '<PrimaryButton label="Speak" playing={speaking} busy={busy ? "Preparing…" : null} onClick={press} />',
    '<PrimaryButton label="Speak" playing={speaking} onClick={press} />',
    "Speak primary button")
s = replace_once(s, '              rows={2}\n', '              rows={2}\n              maxLength={5000}\n', "Speak text maximum")
p.write_text(s, encoding="utf-8")

# Sing: syllables/notes are generated and rendered by the cloud CLI endpoint.
p, s = read("ui/components/SingPanel.tsx")
s = replace_once(s,
    'import type { InfoFn } from "./AnatomyView.tsx";',
    'import type { InfoFn } from "./AnatomyView.tsx";\nimport { cloudVoice, playCloud, stopCloud } from "../cloudAudio.ts";',
    "Sing cloud import")
s = replace_once(s,
    'import { useEffect, useRef, useState } from "react";',
    'import { useEffect, useState } from "react";',
    "Sing remove ref")
s = replace_once(s,
    'import { useSing, playTune, stopSinging, soundingSyllable, sungNow, TUNES, ensureDictionary } from "../singing.ts";',
    'import { useSing, soundingSyllable, sungNow, TUNES, ensureDictionary } from "../singing.ts";',
    "Sing local tune imports")
s = replace_once(s,
    'import { engine } from "../../audio/AudioEngine.ts";\n',
    '',
    "Sing local engine import")
s = replace_once(s,
    'import { canRecord, Clip } from "../../song/record.ts";\n',
    '',
    "Sing local recording import")
s = replace_function(s, 'function SingActions() {', '/** Sing mode\'s right column:',
r'''function SingActions() {
  const lyrics = useSing((s) => s.lyrics);
  const lang = useSing((s) => s.lang);
  const tune = useSing((s) => s.tune);
  const setTune = useSing((s) => s.setTune);
  const tempo = useSing((s) => s.tempo);
  const body = useStore((s) => s.body);
  const [playing, setPlaying] = useState(false);

  const press = async () => {
    if (playing) {
      stopCloud();
      setPlaying(false);
      return;
    }
    setPlaying(true);
    try {
      await playCloud("/render/sing", {
        lyrics,
        lang,
        voice: cloudVoice(body),
        bpm: Math.max(60, Math.min(240, Math.round(110 * tempo))),
      });
    } catch (error) {
      console.error("CHIMERA cloud singing:", error);
    } finally {
      setPlaying(false);
    }
  };

  return (
    <ActionBar label="Song" onSpace={() => void press()}>
      <PrimaryButton label="Sing" playing={playing} onClick={() => void press()} />
      <Menu
        label="Tune"
        icon="note"
        value={tune}
        options={TUNES.map((t) => ({ value: t.id, label: t.name }))}
        onChange={setTune}
      />
    </ActionBar>
  );
}
''',
"Sing remote tune")
s = replace_once(s,
    '        rows={Math.min(4, lyrics.split("\\n").length)}',
    '        rows={Math.min(4, lyrics.split("\\n").length)}\n        maxLength={5000}',
    "Sing lyrics maximum")
p.write_text(s, encoding="utf-8")

# Beatbox: pattern rendering and individual drum pads run on the server.
p, s = read("ui/components/BeatboxPanel.tsx")
s = replace_once(s,
    'import { MAX_BEAT_STEPS } from "../../wasm/wire.ts";',
    'import { MAX_BEAT_STEPS } from "../../wasm/wire.ts";\nimport { cloudVoice, playCloud, stopCloud } from "../cloudAudio.ts";',
    "Beatbox cloud import")
s = replace_once(s,
    '  const beatHit = useStore((s) => s.beatHit);\n',
    '  const body = useStore((s) => s.body);\n',
    "Beatbox remove local hit")
s = replace_once(s,
    '  const hit = (id: string) => {\n    beatHit(id);',
    '  const hit = (id: string) => {\n    void playCloud("/render/beatbox", { voice: cloudVoice(body), preset: id, bpm: 110 }).catch((error) => console.error("CHIMERA cloud pad:", error));',
    "Beatbox remote pads")
s = replace_function(s, 'function BeatActions() {', 'function Transport()',
r'''function BeatActions() {
  const beat = useStore((s) => s.beat);
  const body = useStore((s) => s.body);
  const preset = beat.preset ?? formatBeat(beat.steps);
  const follow = useStore((s) => s.beat.follow);
  const following = useStore((s) => s.beat.following);
  const loadPreset = useStore((s) => s.loadBeatPreset);
  const mic = useStore((s) => s.mic);
  const setMic = useStore((s) => s.setMic);
  const [playing, setPlaying] = useState(false);

  const press = async () => {
    if (following) return;
    if (playing) {
      stopCloud();
      setPlaying(false);
      return;
    }
    setPlaying(true);
    try {
      await playCloud("/render/beatbox", {
        voice: cloudVoice(body),
        preset,
        bpm: beat.bpm,
      });
    } catch (error) {
      console.error("CHIMERA cloud beatbox:", error);
    } finally {
      setPlaying(false);
    }
  };

  return (
    <ActionBar label="Beat" onSpace={() => void press()}>
      <PrimaryButton label="Play beat" playing={playing} busy={following ? "With host" : null} title={following ? "The host's transport is running the beat" : undefined} onClick={() => void press()} />
      <Menu
        label="Pattern"
        value={beat.preset ?? ""}
        options={[...(beat.preset ? [] : [{ value: "", label: "Your beat", disabled: true }]), ...BEAT_PRESETS.map((p) => ({ value: p.name, label: p.name }))]}
        onChange={(name) => loadPreset(name)}
      />
      <Chip on={mic} onClick={() => setMic(!mic)} title="Close-mic effect">
        Mic FX
      </Chip>
      {inPlugin && (
        <Chip on={follow} onClick={() => useStore.getState().setBeatFollow(!follow)} title="Run the pattern with the host's transport">
          Follow
        </Chip>
      )}
    </ActionBar>
  );
}

''',
"Beatbox remote sequencer")
p.write_text(s, encoding="utf-8")

# Bestiary retains its creature illustrations/controls and fetches the rendered animal audio.
p, s = read("ui/components/BestiaryPanel.tsx")
s = replace_once(s,
    'import { CreatureTubes } from "./CreatureTubes.tsx";',
    'import { CreatureTubes } from "./CreatureTubes.tsx";\nimport { cloudVoice, playCloud, stopCloud } from "../cloudAudio.ts";',
    "Bestiary cloud import")
s = replace_function(s, 'function CallActions({ def }: { def: CreatureDef }) {', '/** What the keys play:',
r'''function CallActions({ def }: { def: CreatureDef }) {
  const body = useStore((s) => s.body);
  const [playing, setPlaying] = useState(false);
  const [last, setLast] = useState<string | null>(null);

  const press = async (id: string) => {
    if (playing) {
      stopCloud();
      setPlaying(false);
      return;
    }
    setLast(id);
    setPlaying(true);
    try {
      await playCloud("/render/creature", { creature: def.id });
    } catch (error) {
      console.error("CHIMERA cloud creature:", error);
    } finally {
      setPlaying(false);
    }
  };

  const again = last ?? def.calls[0]?.id;
  return (
    <ActionBar label="Calls" onSpace={() => again && void press(again)}>
      {def.calls.map((c) => (
        <PrimaryButton key={c.id} className="act-call" label={c.name} playing={playing && last === c.id} pressed={last === c.id} title={c.hint} onClick={() => void press(c.id)} />
      ))}
      <Chip toggle={false} onClick={() => void playCloud("/render/play", { voice: cloudVoice(body), vowel: "ɑ" }).catch((error) => console.error("CHIMERA cloud breath:", error))}>
        Breathe
      </Chip>
    </ActionBar>
  );
}
''',
"Bestiary remote creature")
p.write_text(s, encoding="utf-8")

# Play retains the original complete anatomical renderer; the sound is generated remotely.
p, s = read("ui/App.tsx")
s = replace_once(s,
    'import { presetOf, PRESETS } from "./body.ts";',
    'import { presetOf, PRESETS } from "./body.ts";\nimport { cloudVoice, playCloud, stopCloud } from "./cloudAudio.ts";',
    "Play cloud import")
s = replace_function(s, 'function PlayActions() {', 'function PlayRight()',
r'''function PlayActions() {
  const body = useStore((s) => s.body);
  const artic = useStore((s) => s.artic);
  const voiced = useStore((s) => s.source.voiced);
  const setSource = useStore((s) => s.setSource);
  const [playing, setPlaying] = useState(false);

  const vowel = artic.lipAp < 0.25
    ? (artic.lipWidth < 0.5 ? "u" : "i")
    : artic.jaw > 1.25
      ? "ɑ"
      : artic.lipWidth < 0.5 ? "o" : "e";

  const press = async () => {
    if (playing) {
      stopCloud();
      setPlaying(false);
      return;
    }
    setPlaying(true);
    try {
      await playCloud("/render/play", {
        voice: cloudVoice(body),
        vowel: voiced ? vowel : "ɑ",
      });
    } catch (error) {
      console.error("CHIMERA cloud play:", error);
    } finally {
      setPlaying(false);
    }
  };

  return (
    <ActionBar label="Voice" onSpace={() => void press()}>
      <PrimaryButton label="Breathe" icon="breath" playing={playing} onClick={() => void press()} />
      <Chip on={!voiced} onClick={() => setSource({ voiced: !voiced })}>
        Whisper
      </Chip>
    </ActionBar>
  );
}

''',
"Play remote voice")
p.write_text(s, encoding="utf-8")

# Keep the original start() behavior for retry/error-state tests and any non-cloud clients.
# The Android app uses startUi() only for enabling anatomical face dragging; it never starts AudioContext.
p, s = read("ui/store.ts")
s = replace_once(s,
    '  start: () => Promise<void>;',
    '  startUi: () => void;\n  start: () => Promise<void>;',
    "Add UI-only start state to store type")
s = replace_once(s,
    '  start: () => {',
    '''  startUi: () => {
    if (get().started) return;
    set({ started: true, starting: false, startError: null });
  },
  start: () => {''',
    "Add UI-only start implementation")
p.write_text(s, encoding="utf-8")

# In the Android cloud app, face dragging must not start the local real-time voice engine.
p, s = read("ui/components/AnatomyView.tsx")
s = replace_once(s,
    '    if (!st.started) void (st.mode === "play" && !st.hold ? st.toggleBreath() : st.start());',
    '    if (!st.started) st.startUi();',
    "Use UI-only start for anatomy dragging")
p.write_text(s, encoding="utf-8")

# Animate mouth opening while a downloaded cloud clip is playing; do not change face geometry/rendering.
p, s = read("ui/components/AnatomyView.tsx")
s = replace_once(s,
    '    let fTick = 0;\n    let formants: number[] = [];',
    '''    let fTick = 0;
    let formants: number[] = [];
    let cloudAudioActive = false;
    const onCloudPlayback = (event: Event) => {
      cloudAudioActive = Boolean((event as CustomEvent<{ active: boolean }>).detail?.active);
    };
    window.addEventListener("chimera-cloud-playback", onCloudPlayback);''',
    "Anatomy remote audio event")
s = replace_once(s,
    '      const a = tele ? VoiceModel.articFromArray(tele.t.artic) : st.artic;\n      r.face.update(tele, elapsed);',
    '''      const baseArtic = tele ? VoiceModel.articFromArray(tele.t.artic) : st.artic;
      const mouthPulse = cloudAudioActive ? Math.abs(Math.sin(now / 92)) : 0;
      const a = cloudAudioActive
        ? { ...baseArtic, jaw: Math.max(baseArtic.jaw, 0.12 + mouthPulse * 0.72), lipAp: Math.max(baseArtic.lipAp, 0.04 + mouthPulse * 0.22) }
        : baseArtic;
      r.face.update(tele, elapsed);''',
    "Anatomy mouth animation during cloud clip")
s = replace_once(s,
    '      cancelAnimationFrame(raf);\n      ro.disconnect();',
    '      cancelAnimationFrame(raf);\n      window.removeEventListener("chimera-cloud-playback", onCloudPlayback);\n      ro.disconnect();',
    "Anatomy playback listener cleanup")
p.write_text(s, encoding="utf-8")


# Cloud-only keyboard path is enabled only for the Android release build. Tests retain upstream semantics.
p, s = read("ui/store.ts")
s = replace_once(s,
    'import { connectMidi, disconnectMidi, type MidiStatus } from "./midi.ts";',
    'import { cloudVoice, playCloudMelody, stopCloud } from "./cloudAudio.ts";\\nimport { connectMidi, disconnectMidi, type MidiStatus } from "./midi.ts";\\n\\nconst CLOUD_SYNTH = (import.meta as ImportMeta & { env?: { VITE_CLOUD_SYNTH?: string } }).env?.VITE_CLOUD_SYNTH === "true";',
    "Store cloud keyboard import")
s = replace_once(s,
    '  start: () => {\\n    if (get().started)',
    '  start: () => {\\n    if (CLOUD_SYNTH) { get().startUi(); return Promise.resolve(); }\\n    if (get().started)',
    "Cloud builds use UI-only startup")

s = replace_function(s, '  noteOn: (midi, velocity = 96) => {', '  noteOff: (midi) => {',
r'''  noteOn: (midi, velocity = 96) => {
    const held = get().heldNotes.filter((n) => n !== midi).concat(midi);
    set({ heldNotes: held });
    if (inPlugin) {
      if (get().mode === "beatbox") set({ bassNote: midi });
      engine.pluginNote(midi, true, velocity);
      return;
    }
    if (CLOUD_SYNTH) {
      void playCloudMelody("/render/note", {
        midi,
        velocity,
        voice: cloudVoice(get().body),
      }).catch((error) => console.error("CHIMERA cloud keyboard:", error));
      return;
    }
    const s = get();
    const press = ++pressSerial;
    pressOf.set(midi, press);
    if (!s.started && (s.mode === "sing" || (s.mode === "bestiary" && s.keyCall))) {
      const sess = session;
      void s.start().then(() => {
        const t = get();
        if (t.started && session === sess && pressOf.get(midi) === press) t.noteOn(midi, velocity);
      });
      return;
    }
    if (s.mode === "sing") singNoteOn(midi, velocity, s.body);
    else if (s.mode === "bestiary") {
      const pp = creatureById(s.creature)?.params.find((p) => p.role === "pitch");
      const f = pp ? creatureKeyHz(midi, pp) : undefined;
      if (s.keyCall) s.playCall(s.keyCall, f);
      else if (pp && f) s.setCParam(pp.key, f);
    } else if (s.mode === "beatbox") {
      set({ bassNote: midi });
      if (held.length === 1) s.setArtic({ lipAp: -0.25, velum: 0.9 });
      s.setSource({ f0: midiToHz(midi) });
    } else s.setSource({ f0: midiToHz(midi) });
    updateGate(get());
  },
''',
"Route cloud release key presses remotely; preserve upstream test and fallback semantics")
s = replace_function(s, '  noteOff: (midi) => {', '  setView: (v) =>',
r'''  noteOff: (midi) => {
    pressOf.delete(midi);
    const held = get().heldNotes.filter((n) => n !== midi);
    set({ heldNotes: held });
    if (inPlugin) {
      engine.pluginNote(midi, false);
      return;
    }
    if (CLOUD_SYNTH) {
      stopCloud();
      return;
    }
    const s = get();
    if (s.mode === "sing") {
      singNoteOff(midi, s.body);
      return;
    }
    if (s.mode === "beatbox" && !held.length) s.setArtic({ lipAp: beatReady(s.body).lipAp, velum: NEUTRAL.velum });
    if (held.length) {
      const last = held[held.length - 1];
      if (s.mode !== "bestiary") s.setSource({ f0: midiToHz(last) });
      else if (!s.keyCall) {
        const pp = creatureById(s.creature)?.params.find((p) => p.role === "pitch");
        if (pp) s.setCParam(pp.key, creatureKeyHz(last, pp));
      }
    }
    updateGate(get());
  },
''',
"Preserve upstream note release semantics and gate cloud note release")
s = replace_once(s,
    '    void get().start();\\n    connectMidi({\\n      noteOn: (n, v) => {\\n        void get().start();',
    '    if (!CLOUD_SYNTH) void get().start();\\n    connectMidi({\\n      noteOn: (n, v) => {\\n        if (!CLOUD_SYNTH) void get().start();',
    "MIDI must not initialize local audio in cloud builds")
p.write_text(s, encoding="utf-8")

p, s = read("ui/components/Keys.tsx")
s = replace_once(s, '  const start = useStore((s) => s.start);\n', '', "Remove keyboard start hook")
s = replace_once(s, '      void start();\n      noteOn(midi);', '      noteOn(midi);', "Remove computer-keyboard local start")
s = replace_once(s, '  }, [noteOn, noteOff, start]);', '  }, [noteOn, noteOff]);', "Remove keyboard start dependency")
s = replace_once(s, '    void start();\n    noteOn(m);', '    noteOn(m);', "Remove piano-touch local start")
p.write_text(s, encoding="utf-8")

# Keep lightweight lyric-to-syllable mapping; no local voice synthesis is invoked.\n\n# Replace the simple audio helper with OGG + exact server-generated articulator-track playback.
write("ui/cloudAudio.ts", r'''const CLOUD_BASE = "https://geradololiconkpol-ia-telegranm.hf.space";

type ArticulationTrack = {
  rate: number;
  body?: string;
  keys: string[];
  frames: number[][];
};

let activeAudio: HTMLAudioElement | null = null;
let activeUrl: string | null = null;
let animationFrame = 0;

function announce(active: boolean): void {
  if (typeof window !== "undefined") window.dispatchEvent(new CustomEvent("chimera-cloud-playback", { detail: { active } }));
}

function emitArticulation(artic: Record<string, number> | null, body?: string): void {
  if (typeof window !== "undefined") window.dispatchEvent(new CustomEvent("chimera-cloud-articulation", {
    detail: artic ? { artic, body } : { reset: true },
  }));
}

export function cloudVoice(body: { female: number; child: number }): "male" | "female" | "child" {
  if (body.child >= 0.5) return "child";
  if (body.female >= 0.5) return "female";
  return "male";
}

export function stopCloud(): void {
  if (animationFrame) cancelAnimationFrame(animationFrame);
  animationFrame = 0;
  const audio = activeAudio;
  activeAudio = null;
  if (audio) {
    audio.pause();
    audio.currentTime = 0;
    audio.removeAttribute("src");
    audio.load();
  }
  if (activeUrl) URL.revokeObjectURL(activeUrl);
  activeUrl = null;
  announce(false);
  emitArticulation(null);
}

async function checkedBlob(response: Response): Promise<Blob> {
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(detail || ("Cloud render failed: HTTP " + response.status));
  }
  const blob = await response.blob();
  if (blob.size < 32 || (blob.type && !blob.type.includes("audio"))) {
    throw new Error("The server did not return a valid audio file.");
  }
  return blob;
}

async function playBlob(blob: Blob, track?: ArticulationTrack): Promise<void> {
  const url = URL.createObjectURL(blob);
  const audio = new Audio(url);
  activeAudio = audio;
  activeUrl = url;
  audio.preload = "auto";
  try {
    const ended = new Promise<void>((resolve, reject) => {
      audio.addEventListener("ended", () => resolve(), { once: true });
      audio.addEventListener("pause", () => resolve(), { once: true });
      audio.addEventListener("error", () => reject(new Error("Audio playback failed.")), { once: true });
    });
    await audio.play();
    announce(true);

    let lastFrame = -1;
    const animate = () => {
      if (activeAudio !== audio) return;
      if (track && track.frames.length && track.keys.length) {
        const index = Math.min(track.frames.length - 1, Math.floor(audio.currentTime * track.rate));
        if (index >= 0 && index !== lastFrame) {
          lastFrame = index;
          const values = track.frames[index];
          const artic: Record<string, number> = {};
          track.keys.forEach((key, i) => {
            if (typeof values?.[i] === "number") artic[key] = values[i];
          });
          emitArticulation(artic, track.body);
        }
      }
      animationFrame = requestAnimationFrame(animate);
    };
    animate();
    await ended;
  } finally {
    if (activeAudio === audio) activeAudio = null;
    if (activeUrl === url) activeUrl = null;
    if (animationFrame) cancelAnimationFrame(animationFrame);
    animationFrame = 0;
    URL.revokeObjectURL(url);
    announce(false);
    emitArticulation(null);
  }
}

export async function playCloud(path: string, payload: Record<string, unknown>): Promise<void> {
  stopCloud();
  const response = await fetch(CLOUD_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
    credentials: "omit",
  });
  await playBlob(await checkedBlob(response));
}

export async function playCloudMelody(path: string, payload: Record<string, unknown>): Promise<void> {
  stopCloud();
  const response = await fetch(CLOUD_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
    credentials: "omit",
  });
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 700);
    throw new Error(detail || ("Cloud melody render failed: HTTP " + response.status));
  }
  const result = await response.json() as { audio_url: string; articulation_url: string };
  if (!result.audio_url || !result.articulation_url) {
    throw new Error("The cloud server did not return audio and articulation tracks.");
  }
  const [audioResponse, articulationResponse] = await Promise.all([
    fetch(CLOUD_BASE + result.audio_url, { cache: "no-store", credentials: "omit" }),
    fetch(CLOUD_BASE + result.articulation_url, { cache: "no-store", credentials: "omit" }),
  ]);
  if (!articulationResponse.ok) throw new Error("Could not download the synchronized mouth movement.");
  const [blob, track] = await Promise.all([
    checkedBlob(audioResponse),
    articulationResponse.json() as Promise<ArticulationTrack>,
  ]);
  await playBlob(blob, track);
}
''')

p, s = read("ui/components/SingPanel.tsx")
s = replace_once(s,
    'import { cloudVoice, playCloud, stopCloud } from "../cloudAudio.ts";',
    'import { cloudVoice, playCloud, playCloudMelody, stopCloud } from "../cloudAudio.ts";',
    "Sing config playback import")
s = replace_once(s,
    'await playCloud("/render/sing", {',
    'await playCloudMelody("/render/sing", {',
    "Use synchronized cloud singing endpoint")
s = replace_once(s,
    '/** The language Latin-script words are read in, in Sing and Speak (other scripts are read by their own). */',
r'''type UploadedMelodyConfig = {
  name: string;
  lyrics: string;
  lang: "en" | "tr";
  bpm: number;
  vibrato: number;
  t0?: number;
  notes: [number, number][];
};

function MelodyConfigs() {
  const body = useStore((s) => s.body);
  const [config, setConfig] = useState<UploadedMelodyConfig | null>(null);
  const [error, setError] = useState("");
  const [playing, setPlaying] = useState(false);
  const [status, setStatus] = useState("Upload a .json melody file prepared for CHIMERA.");

  const loadConfig = async (file?: File) => {
    if (!file) return;
    setError("");
    stopCloud();
    setPlaying(false);
    try {
      if (file.size > 256 * 1024) throw new Error("The config file must be smaller than 256 KB.");
      const raw = JSON.parse(await file.text()) as Record<string, unknown>;
      if (typeof raw.lyrics !== "string" || !raw.lyrics.trim()) throw new Error("The config needs a lyrics field.");
      if (raw.lyrics.length > 5000) throw new Error("Lyrics cannot exceed 5,000 characters.");
      if (!Array.isArray(raw.notes) || raw.notes.length < 1 || raw.notes.length > 500) throw new Error("The config needs 1–500 notes.");
      const notes = raw.notes.map((item): [number, number] => {
        let pair: number[];
        if (Array.isArray(item)) pair = [Number(item[0]), Number(item[1])];
        else if (item && typeof item === "object") {
          const obj = item as Record<string, unknown>;
          pair = [Number(obj.midi ?? obj.pitch ?? 0), Number(obj.beats ?? obj.duration ?? 1)];
        } else pair = [NaN, NaN];
        if (!Number.isFinite(pair[0]) || !Number.isFinite(pair[1]) || pair[0] < 0 || pair[0] > 127 || pair[1] <= 0 || pair[1] > 16) {
          throw new Error("Each note must have MIDI pitch 0–127 and duration 0–16 beats.");
        }
        return [pair[0], pair[1]];
      });
      const bpm = Number(raw.bpm ?? 110);
      const vibrato = Number(raw.vibrato ?? 35);
      const lang = raw.lang === "tr" ? "tr" : "en";
      if (!Number.isFinite(bpm) || bpm < 60 || bpm > 240) throw new Error("Tempo must be between 60 and 240 BPM.");
      if (!Number.isFinite(vibrato) || vibrato < 0 || vibrato > 120) throw new Error("Vibrato must be between 0 and 120 cents.");
      if (!notes.some((item) => item[0] > 0)) throw new Error("The config needs at least one sounding note.");
      const loaded: UploadedMelodyConfig = {
        name: typeof raw.name === "string" ? raw.name.slice(0, 100) : file.name,
        lyrics: raw.lyrics,
        lang,
        bpm: Math.round(bpm),
        vibrato,
        t0: Number(raw.t0 ?? 0.3),
        notes,
      };
      setConfig(loaded);
      setStatus(loaded.name + " · " + notes.filter((item) => item[0] > 0).length + " sounding notes · " + loaded.bpm + " BPM");
    } catch (e) {
      setConfig(null);
      setError(e instanceof Error ? e.message : String(e));
      setStatus("Config could not be loaded.");
    }
  };

  const press = async () => {
    if (playing) {
      stopCloud();
      setPlaying(false);
      return;
    }
    if (!config) return;
    setPlaying(true);
    setError("");
    try {
      await playCloudMelody("/render/config", { ...config, voice: cloudVoice(body) });
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setPlaying(false);
    }
  };

  useEffect(() => () => stopCloud(), []);
  return (
    <section className="screen melody-config" style={{ padding: 12, display: "grid", gap: 8 }}>
      <strong>Melody Configs</strong>
      <span className="dim">Upload a prepared JSON file. The cloud renders the singing and returns OGG audio plus synchronized tongue, jaw, lips and palate movement.</span>
      <input type="file" accept=".json,application/json" aria-label="Upload CHIMERA melody config" onChange={(event) => void loadConfig(event.target.files?.[0])} />
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
        <button className="chip" type="button" disabled={!config} onClick={() => void press()}>{playing ? "Stop config" : "Play config"}</button>
        <a className="chip" href="/CHIMERA-Melody-Template.json" download="CHIMERA-Melody-Template.json">Download template</a>
      </div>
      <span className="dim" role="status">{status}</span>
      {error && <span role="alert" style={{ color: "#ff9b9b" }}>{error}</span>}
    </section>
  );
}

/** The language Latin-script words are read in, in Sing and Speak (other scripts are read by their own). */''',
"Add melody config upload and playback")
s = replace_once(s,
    '      {!inPlugin && <SingActions />}\n      <Screen watch className="s-roll"',
    '      {!inPlugin && <SingActions />}\n      {!inPlugin && <MelodyConfigs />}\n      <Screen watch className="s-roll"',
    "Show Melody Configs in Sing mode")
s = replace_once(s, '  useEffect(ensureDictionary, []);\n', '', "Disable local dictionary loading for cloud lyrics")
s = replace_once(s,
    'import { useSing, soundingSyllable, sungNow, TUNES, ensureDictionary } from "../singing.ts";',
    'import { useSing, soundingSyllable, sungNow, TUNES } from "../singing.ts";',
    "Remove local dictionary import")
p.write_text(s, encoding="utf-8")

# A small original starter melody. Uploaded files are user-editable and contain no synthesis engine.
template = """{
  "name": "CHIMERA Nova - Melody Template",
  "lyrics": "la la la la la la la la",
  "lang": "en",
  "bpm": 108,
  "vibrato": 35,
  "t0": 0.3,
  "notes": [[60, 1.0], [64, 0.5], [67, 0.5], [69, 1.0], [67, 0.5], [64, 0.5], [62, 1.0], [60, 1.0]]
}
"""
Path("upstream/chimera-vocal-synth/public").mkdir(parents=True, exist_ok=True)
Path("upstream/chimera-vocal-synth/public/CHIMERA-Melody-Template.json").write_text(template, encoding="utf-8")

# Replay the 17 server-rendered articulators while the downloaded melody audio plays.
p, s = read("ui/components/AnatomyView.tsx")
s = replace_once(s,
    '    let cloudAudioActive = false;\n    const onCloudPlayback = (event: Event) => {',
    '''    let cloudAudioActive = false;
    let cloudArtic: Partial<HumanArtic> | null = null;
    const onCloudArticulation = (event: Event) => {
      const detail = (event as CustomEvent<{ artic?: Partial<HumanArtic>; reset?: boolean }>).detail;
      cloudArtic = detail?.reset ? null : (detail?.artic ?? null);
    };
    window.addEventListener("chimera-cloud-articulation", onCloudArticulation);
    const onCloudPlayback = (event: Event) => {''',
    "Anatomy listen to server articulation frames")
s = replace_once(s,
    '''      const baseArtic = tele ? VoiceModel.articFromArray(tele.t.artic) : st.artic;
      const mouthPulse = cloudAudioActive ? Math.abs(Math.sin(now / 92)) : 0;
      const a = cloudAudioActive
        ? { ...baseArtic, jaw: Math.max(baseArtic.jaw, 0.12 + mouthPulse * 0.72), lipAp: Math.max(baseArtic.lipAp, 0.04 + mouthPulse * 0.22) }
        : baseArtic;''',
    '''      const baseArtic = tele ? VoiceModel.articFromArray(tele.t.artic) : st.artic;
      const mouthPulse = cloudAudioActive ? Math.abs(Math.sin(now / 92)) : 0;
      const a = cloudArtic
        ? { ...baseArtic, ...cloudArtic }
        : cloudAudioActive
          ? {
              ...baseArtic,
              jaw: Math.max(baseArtic.jaw, 0.12 + mouthPulse * 0.72),
              lipAp: Math.max(baseArtic.lipAp, 0.04 + mouthPulse * 0.22),
              tbX: baseArtic.tbX + Math.sin(now / 230) * 0.24,
              tbY: baseArtic.tbY + Math.cos(now / 190) * 0.18,
              ttY: baseArtic.ttY + Math.sin(now / 170) * 0.16,
            }
          : baseArtic;''',
    "Apply full articulator frame to vocal tract")
s = replace_once(s,
    '      window.removeEventListener("chimera-cloud-playback", onCloudPlayback);\n      ro.disconnect();',
    '      window.removeEventListener("chimera-cloud-playback", onCloudPlayback);\n      window.removeEventListener("chimera-cloud-articulation", onCloudArticulation);\n      ro.disconnect();',
    "Anatomy articulation listener cleanup")
p.write_text(s, encoding="utf-8")

print("Hybrid cloud patch applied: remote piano, remote lyric/config rendering, and 17 synchronized mouth articulators.")


# Ensure lyric typing is just text input; the server performs phoneme conversion and singing.
p, s = read("ui/components/SingPanel.tsx")
s = replace_function(s, 'function SingActions() {', '/** Sing mode\'s right column:',
r'''function SingActions() {
  const lyrics = useSing((s) => s.lyrics);
  const lang = useSing((s) => s.lang);
  const tempo = useSing((s) => s.tempo);
  const body = useStore((s) => s.body);
  const [playing, setPlaying] = useState(false);
  const press = async () => {
    if (playing) {
      stopCloud();
      setPlaying(false);
      return;
    }
    setPlaying(true);
    try {
      await playCloudMelody("/render/sing", {
        lyrics,
        lang,
        voice: cloudVoice(body),
        bpm: Math.max(60, Math.min(240, Math.round(110 * tempo))),
      });
    } catch (error) {
      if (!(error instanceof DOMException && error.name === "AbortError")) {
        console.error("CHIMERA cloud singing:", error);
      }
    } finally {
      setPlaying(false);
    }
  };
  return (
    <ActionBar label="Song" onSpace={() => void press()}>
      <PrimaryButton label="Sing" playing={playing} onClick={() => void press()} />
    </ActionBar>
  );
}
''',
"Remove local tune picker; cloud lyrics use server melody")
s = replace_once(s,
    'import { cloudVoice, playCloud, playCloudMelody, stopCloud } from "../cloudAudio.ts";',
    'import { cloudVoice, playCloudMelody, stopCloud } from "../cloudAudio.ts";',
    "Remove unused cloud audio import")
s = replace_once(s,
    'import { useSing, soundingSyllable, sungNow, TUNES } from "../singing.ts";',
    'import { useSing, soundingSyllable, sungNow } from "../singing.ts";',
    "Remove local tune catalog from Sing")
s = replace_once(s,
    'import { Menu } from "./Controls.tsx";\n',
    '',
    "Remove local tune menu")
s = replace_once(s,
    '<span className="dim">No words: the keys sing “ah”.</span>',
    '<span className="dim">Lyrics are sent to the cloud for syllable and melody rendering.</span>',
    "Clarify remote lyric processing")
p.write_text(s, encoding="utf-8")

# Replace the playback helper with request cancellation and synchronized articulation frames.
write("ui/cloudAudio.ts", r'''const CLOUD_BASE = "https://geradololiconkpol-ia-telegranm.hf.space";

type ArticulationTrack = {
  rate: number;
  body?: string;
  keys: string[];
  frames: number[][];
};

let activeAudio: HTMLAudioElement | null = null;
let activeUrl: string | null = null;
let activeController: AbortController | null = null;
let animationFrame = 0;
let generation = 0;

function announce(active: boolean): void {
  if (typeof window !== "undefined") {
    if (typeof window !== "undefined") window.dispatchEvent(new CustomEvent("chimera-cloud-playback", { detail: { active } }));
  }
}

function emitArticulation(artic: Record<string, number> | null, body?: string): void {
  if (typeof window !== "undefined") {
    if (typeof window !== "undefined") window.dispatchEvent(new CustomEvent("chimera-cloud-articulation", {
      detail: artic ? { artic, body } : { reset: true },
    }));
  }
}

export function cloudVoice(body: { female: number; child: number }): "male" | "female" | "child" {
  if (body.child >= 0.5) return "child";
  if (body.female >= 0.5) return "female";
  return "male";
}

export function stopCloud(): void {
  generation++;
  activeController?.abort();
  activeController = null;
  if (animationFrame) cancelAnimationFrame(animationFrame);
  animationFrame = 0;
  const audio = activeAudio;
  activeAudio = null;
  if (audio) {
    audio.pause();
    audio.currentTime = 0;
    audio.removeAttribute("src");
    audio.load();
  }
  if (activeUrl) URL.revokeObjectURL(activeUrl);
  activeUrl = null;
  announce(false);
  emitArticulation(null);
}

async function checkedBlob(response: Response): Promise<Blob> {
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(detail || ("Cloud render failed: HTTP " + response.status));
  }
  const blob = await response.blob();
  if (blob.size < 32 || (blob.type && !blob.type.includes("audio"))) {
    throw new Error("The server did not return a valid audio file.");
  }
  return blob;
}

async function playBlob(blob: Blob, track: ArticulationTrack | undefined, token: number): Promise<void> {
  if (token !== generation) return;
  const url = URL.createObjectURL(blob);
  const audio = new Audio(url);
  activeAudio = audio;
  activeUrl = url;
  audio.preload = "auto";
  try {
    const ended = new Promise<void>((resolve, reject) => {
      audio.addEventListener("ended", () => resolve(), { once: true });
      audio.addEventListener("pause", () => resolve(), { once: true });
      audio.addEventListener("error", () => reject(new Error("Audio playback failed.")), { once: true });
    });
    await audio.play();
    if (token !== generation) {
      audio.pause();
      return;
    }
    announce(true);
    let lastFrame = -1;
    const animate = () => {
      if (activeAudio !== audio || token !== generation) return;
      if (track && track.frames.length && track.keys.length) {
        const index = Math.min(track.frames.length - 1, Math.floor(audio.currentTime * track.rate));
        if (index >= 0 && index !== lastFrame) {
          lastFrame = index;
          const values = track.frames[index];
          const artic: Record<string, number> = {};
          track.keys.forEach((key, i) => {
            if (typeof values?.[i] === "number") artic[key] = values[i];
          });
          emitArticulation(artic, track.body);
        }
      }
      animationFrame = requestAnimationFrame(animate);
    };
    animate();
    await ended;
  } finally {
    if (activeAudio === audio) activeAudio = null;
    if (activeUrl === url) activeUrl = null;
    if (animationFrame) cancelAnimationFrame(animationFrame);
    animationFrame = 0;
    URL.revokeObjectURL(url);
    if (token === generation) {
      activeController = null;
      announce(false);
      emitArticulation(null);
    }
  }
}

export async function playCloud(path: string, payload: Record<string, unknown>): Promise<void> {
  stopCloud();
  const token = generation;
  const controller = new AbortController();
  activeController = controller;
  const response = await fetch(CLOUD_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
    credentials: "omit",
    signal: controller.signal,
  });
  if (token !== generation) return;
  await playBlob(await checkedBlob(response), undefined, token);
}

export async function playCloudMelody(path: string, payload: Record<string, unknown>): Promise<void> {
  stopCloud();
  const token = generation;
  const controller = new AbortController();
  activeController = controller;
  const response = await fetch(CLOUD_BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
    credentials: "omit",
    signal: controller.signal,
  });
  if (token !== generation) return;
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 700);
    throw new Error(detail || ("Cloud melody render failed: HTTP " + response.status));
  }
  const result = await response.json() as { audio_url: string; articulation_url: string };
  if (token !== generation) return;
  if (!result.audio_url || !result.articulation_url) {
    throw new Error("The cloud server did not return audio and articulation tracks.");
  }
  const [audioResponse, articulationResponse] = await Promise.all([
    fetch(CLOUD_BASE + result.audio_url, { cache: "no-store", credentials: "omit", signal: controller.signal }),
    fetch(CLOUD_BASE + result.articulation_url, { cache: "no-store", credentials: "omit", signal: controller.signal }),
  ]);
  if (token !== generation) return;
  if (!articulationResponse.ok) throw new Error("Could not download the synchronized mouth movement.");
  const [blob, track] = await Promise.all([
    checkedBlob(audioResponse),
    articulationResponse.json() as Promise<ArticulationTrack>,
  ]);
  if (token !== generation) return;
  await playBlob(blob, track, token);
}
''')

print("Cloud playback now cancels pending requests on key release and streams note/melody mouth tracks.")

print("Hybrid UI patch applied: original anatomy untouched; Play, Speak, Sing, Beatbox and Bestiary request server audio; local AudioContext startup disabled.")
