import difflib
import json
import os
import re
import subprocess
import urllib.request
import wave
from pathlib import Path
from typing import List

import numpy as np
from faster_whisper import WhisperModel
from google.genai import types
from groq import Groq
from gtts import gTTS
from config import DATA_DIR, VIDEO_STUDIO_DIR, get_gemini_client, load_keys

VO_WAV = VIDEO_STUDIO_DIR / "public" / "vo.wav"
TIMING_JSON = VIDEO_STUDIO_DIR / "src" / "timing.json"


def synth_vo_wav(full_text: str, out_wav: Path):
    el_key = os.environ.get("ELEVENLABS_API_KEY")
    if el_key:
        voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb")
        try:
            print("-> Agen Suara memakai ElevenLabs...")
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                data=json.dumps({"text": full_text, "model_id": "eleven_flash_v2_5"}).encode("utf-8"),
                headers={"xi-api-key": el_key, "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = out_wav.with_suffix(".el.mp3")
                raw.write_bytes(r.read())
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw), "-ar", "24000", "-ac", "1", str(out_wav)], check=True)
                return
        except Exception as e:
            print(f"-> ElevenLabs dilewati ({e})")

    tts_client = get_gemini_client("KEY_AGEN_SUARA", api_version="v1beta")
    voice_name = os.environ.get("GEMINI_VOICE", "Puck")
    for tts_model in ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]:
        try:
            print(f"-> Agen Suara memakai {tts_model} ({voice_name})...")
            resp = tts_client.models.generate_content(
                model=tts_model,
                contents=full_text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name))
                    ),
                ),
            )
            for part in resp.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    data = part.inline_data.data
                    raw = out_wav.with_suffix(".raw.wav")
                    if data[:4] == b"RIFF":
                        raw.write_bytes(data)
                    else:
                        with wave.open(str(raw), "wb") as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(24000)
                            wf.writeframes(data)
                    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw), "-ar", "24000", "-ac", "1", str(out_wav)], check=True)
                    return
        except Exception as e:
            print(f"-> {tts_model} dilewati ({e})")

    print("-> Memakai cadangan gTTS...")
    raw_mp3 = out_wav.with_suffix(".raw.mp3")
    gTTS(text=full_text, lang="id").save(str(raw_mp3))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_mp3), "-filter:a", "atempo=1.12", "-ar", "24000", "-ac", "1", str(out_wav)], check=True)


def get_duration(p: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def get_whisper_words(audio_path: Path) -> List[dict]:
    groq_key = os.environ.get("GROQ_API_KEY")
    if groq_key and "TEMPEL_" not in groq_key:
        try:
            print("-> Menyelaraskan timing kata dengan Groq Whisper...")
            gclient = Groq(api_key=groq_key)
            with open(audio_path, "rb") as f:
                tr = gclient.audio.transcriptions.create(
                    file=(audio_path.name, f.read()),
                    model="whisper-large-v3",
                    language="id",
                    response_format="verbose_json",
                    timestamp_granularities=["word"],
                )
            words = []
            for w in (tr.words or []):
                txt = w.get("word") if isinstance(w, dict) else w.word
                st = w.get("start") if isinstance(w, dict) else w.start
                en = w.get("end") if isinstance(w, dict) else w.end
                words.append({"w": txt.strip(), "s": float(st), "e": float(en)})
            if words:
                return words
        except Exception as e:
            print(f"-> Groq Whisper dilewati ({e}), pakai Whisper lokal...")

    res = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(audio_path), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
        capture_output=True, check=True,
    )
    audio_np = np.frombuffer(res.stdout, np.int16).astype(np.float32) / 32768.0
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_np, language="id", word_timestamps=True)
    return [{"w": w.word.strip(), "s": float(w.start), "e": float(w.end)} for seg in segments if seg.words for w in seg.words]


def build_exact_timing(sentences: List[dict], whisp: List[dict], total_dur: float) -> dict:
    norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
    orig_flat = [(si, wi, w) for si, s in enumerate(sentences) for wi, w in enumerate(s["text"].split())]
    orig_keys = [norm(x[2]) for x in orig_flat]
    whisp_keys = [norm(w["w"]) for w in whisp]

    slots = [None] * len(orig_flat)
    if whisp:
        sm = difflib.SequenceMatcher(None, orig_keys, whisp_keys)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag in ("equal", "replace") and (i2 - i1) > 0 and (j2 - j1) > 0:
                span_s = whisp[j1]["s"]
                span_e = whisp[j2 - 1]["e"]
                n = i2 - i1
                for k in range(n):
                    if tag == "equal" and n == (j2 - j1):
                        slots[i1 + k] = (whisp[j1 + k]["s"], whisp[j1 + k]["e"])
                    else:
                        t0 = span_s + (span_e - span_s) * (k / n)
                        t1 = span_s + (span_e - span_s) * ((k + 1) / n)
                        slots[i1 + k] = (t0, t1)

    # Interpolasi kata yang terlewat agar 100% mulus tanpa celah
    idx = 0
    while idx < len(slots):
        if slots[idx] is None:
            prev_t = slots[idx - 1][1] if idx > 0 and slots[idx - 1] else 0.0
            nxt = idx
            while nxt < len(slots) and slots[nxt] is None:
                nxt += 1
            next_t = slots[nxt][0] if nxt < len(slots) and slots[nxt] else total_dur
            gap_n = nxt - idx
            for k in range(gap_n):
                t0 = prev_t + (next_t - prev_t) * (k / gap_n)
                t1 = prev_t + (next_t - prev_t) * ((k + 1) / gap_n)
                slots[idx + k] = (t0, t1)
            idx = nxt
        else:
            idx += 1

    out_sentences = []
    cursor = 0
    for s in sentences:
        words_raw = s["text"].split()
        w_list = []
        for w in words_raw:
            t0, t1 = slots[cursor]
            w_list.append({"w": w, "s": round(t0, 3), "e": round(max(t0 + 0.04, t1), 3)})
            cursor += 1
        out_sentences.append({
            "text": s["text"],
            "start": w_list[0]["s"],
            "end": w_list[-1]["e"],
            "highlight": s.get("highlight", []),
            "words": w_list,
        })

    return {"duration": round(total_dur, 2), "has_audio": True, "sentences": out_sentences}


if __name__ == "__main__":
    load_keys()
    VO_WAV.parent.mkdir(parents=True, exist_ok=True)
    TIMING_JSON.parent.mkdir(parents=True, exist_ok=True)

    script_file = DATA_DIR / "2_script.json"
    if not script_file.exists():
        raise SystemExit("ERROR: Jalankan dulu agent/2_naskah.py!")

    script = json.loads(script_file.read_text(encoding="utf-8"))
    full_text = " ".join(s["text"].strip() for s in script["sentences"])

    synth_vo_wav(full_text, VO_WAV)
    total_dur = get_duration(VO_WAV)
    whisp_words = get_whisper_words(VO_WAV)
    timing_data = build_exact_timing(script["sentences"], whisp_words, total_dur)

    TIMING_JSON.write_text(json.dumps(timing_data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Suara & timing.json 0% typo selesai! ({len(timing_data['sentences'])} kalimat, {total_dur:.2f}s)")