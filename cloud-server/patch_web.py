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
  window.dispatchEvent(new CustomEvent("chimera-cloud-playback", { detail: { active } }));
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

print("Hybrid UI patch applied: original anatomy untouched; Play, Speak, Sing, Beatbox and Bestiary request server audio; local AudioContext startup disabled.")
