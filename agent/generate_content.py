import json
import os
import re
import subprocess
import urllib.request
import wave
from pathlib import Path
from typing import List, Literal, Optional

import numpy as np
from faster_whisper import WhisperModel
from google import genai
from google.genai import types
from gtts import gTTS
from pydantic import BaseModel, Field

if not os.environ.get("GEMINI_API_KEY"):
    raise SystemExit('ERROR: GEMINI_API_KEY belum diisi!')

BASE_DIR = Path(__file__).resolve().parent.parent
VIDEO_DATA_PATH = BASE_DIR / "video-studio" / "src" / "data" / "video_plan.json"
VOICEOVER_OUT = BASE_DIR / "video-studio" / "public" / "voiceover.mp3"
MODELS_DIR = BASE_DIR / "video-studio" / "public" / "models"
TEMP_DIR = BASE_DIR / "agent" / "temp"

client = genai.Client()
# Gemini TTS wajib api_version='v1beta'
tts_client = genai.Client(http_options={"api_version": "v1beta"})


class InfoCard(BaseModel):
    title: str = Field(description="Judul singkat kuning, maks 4 kata")
    subtitle: str = Field(description="Penjelasan ringkas putih, maks 10 kata")


class GeneratedScene(BaseModel):
    id: int
    scene_type: Literal[
        "ai_illustration",
        "glb_model",
        "stat_counter",
        "comparison_split",
        "flowchart_steps",
        "kinetic_quote",
    ]
    section_title: str = Field(description="Judul 2 baris dipisah \\n, maks 3 kata per baris")
    narration: str = Field(description="1 kalimat padat berenergi tinggi dalam bahasa Indonesia")
    info_card: Optional[InfoCard] = None
    svg_markup: Optional[str] = Field(
        description="Kode SVG vektor rapi & berwarna (<svg viewBox='0 0 320 320'>...</svg>) yang menggambarkan objek utama scene ini (WAJIB diisi untuk ai_illustration, kinetic_quote, dan stat_counter)"
    )
    glb_file: Optional[str] = None
    callout_label: Optional[str] = Field(description="Label huruf kapital 2-3 kata, misal: SAYAP ELIPS")
    stat_number: Optional[int] = None
    stat_suffix: Optional[str] = None
    stat_label: Optional[str] = None
    left_title: Optional[str] = None
    left_points: Optional[List[str]] = None
    right_title: Optional[str] = None
    right_points: Optional[List[str]] = None
    steps: Optional[List[str]] = None
    highlight_text: Optional[str] = None


class GeneratedScript(BaseModel):
    title: str
    scenes: List[GeneratedScene] = Field(description="Buat 6-7 scene cepat & bervariasi")


def clean_svg(svg: Optional[str]) -> Optional[str]:
    if not svg or "<svg" not in svg:
        return None
    svg = re.sub(r"<script.*?</script>", "", svg, flags=re.DOTALL | re.IGNORECASE)
    svg = re.sub(
        r"<svg\b([^>]*)>",
        lambda m: '<svg style="width:100%;height:100%" '
        + re.sub(r'\s*(width|height|style)=["\'][^"\']*["\']', "", m.group(1))
        + ">",
        svg,
        count=1,
    )
    return svg


def generate_script(topic: str, available_glb: List[str]) -> GeneratedScript:
    glb_info = (
        f"Model 3D .glb tersedia: {available_glb}. Boleh pakai scene_type='glb_model'."
        if available_glb
        else "Belum ada file .glb, JANGAN gunakan scene_type='glb_model'."
    )
    system_prompt = f"""
    Kamu sutradara video explainer vertikal ala @elevenbyte.id & Kurzgesagt.
    Aturan WAJIB:
    1. Buat 6-7 scene pendek (masing-masing 1 kalimat padat berenergi, tanpa kata slang ambigu seperti 'lo/gue').
    2. WAJIB variasikan scene_type ('kinetic_quote', 'ai_illustration', 'stat_counter', 'comparison_split', 'flowchart_steps').
    3. {glb_info}
    4. UNTUK setiap scene 'ai_illustration', 'kinetic_quote', dan 'stat_counter', WAJIB buat 'svg_markup' berupa ilustrasi vektor SVG yang detail, berwarna cerah (#FACC15, #38BDF8, #F8FAFC, #EF4444, #10B981), dengan <svg viewBox="0 0 320 320"> dan minimal 5 elemen bentuk (<path>, <circle>, <rect>, <polygon>) yang benar-benar menggambarkan topik (contoh: pesawat tempur, mesin jet, radar, paru-paru, baterai, dll). JANGAN taruh teks di dalam SVG.
    """
    last_err = None
    for m in ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]:
        try:
            print(f"   -> Menulis skrip & ilustrasi vektor dengan {m}...")
            resp = client.models.generate_content(
                model=m,
                contents=f"Buatkan video Shorts 35 detik untuk topik: {topic}",
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=GeneratedScript,
                ),
            )
            return GeneratedScript.model_validate_json(resp.text)
        except Exception as e:
            print(f"   -> {m} dilewati ({e})")
            last_err = e
    raise last_err


def synth_full_audio(full_text: str, mp3_out: Path):
    el_key = os.environ.get("ELEVENLABS_API_KEY")
    if el_key:
        voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb")
        try:
            print("   -> Membuat suara dengan ElevenLabs...")
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                data=json.dumps({"text": full_text, "model_id": "eleven_flash_v2_5"}).encode("utf-8"),
                headers={"xi-api-key": el_key, "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                raw_mp3 = mp3_out.with_suffix(".el.mp3")
                raw_mp3.write_bytes(r.read())
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_mp3), "-ar", "24000", "-ac", "1", "-b:a", "128k", str(mp3_out)], check=True)
                return
        except Exception as e:
            print(f"   -> ElevenLabs gagal ({e}), pindah ke Gemini TTS...")

    raw_wav = mp3_out.with_suffix(".wav")
    voice_name = os.environ.get("GEMINI_VOICE", "Puck")
    for tts_model in ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]:
        try:
            print(f"   -> Membuat suara ekspresif ({voice_name}) dengan {tts_model} (v1beta)...")
            resp = tts_client.models.generate_content(
                model=tts_model,
                contents=full_text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                        )
                    ),
                ),
            )
            for part in resp.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    data = part.inline_data.data
                    if data[:4] == b"RIFF":
                        raw_wav.write_bytes(data)
                    else:
                        with wave.open(str(raw_wav), "wb") as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(24000)
                            wf.writeframes(data)
                    subprocess.run(
                        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_wav), "-filter:a", "atempo=1.08", "-ar", "24000", "-ac", "1", "-b:a", "128k", str(mp3_out)],
                        check=True,
                    )
                    return
        except Exception as e:
            print(f"   -> {tts_model} gagal: {e}")

    print("   -> Memakai cadangan terakhir gTTS...")
    raw_mp3 = mp3_out.with_suffix(".raw.mp3")
    gTTS(text=full_text, lang="id").save(str(raw_mp3))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_mp3), "-filter:a", "atempo=1.18", "-ar", "24000", "-ac", "1", "-b:a", "128k", str(mp3_out)], check=True)


def get_audio_duration(file_path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(file_path)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def load_audio_16k(audio_path: Path) -> np.ndarray:
    res = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(audio_path), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(res.stdout, np.int16).astype(np.float32) / 32768.0


def extract_word_timestamps(audio_path: Path) -> List[dict]:
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(load_audio_16k(audio_path), language="id", word_timestamps=True)
    words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    return words


def align_scenes(scenes: List[GeneratedScene], words: List[dict], total_dur: float) -> List[dict]:
    counts = [max(1, len(s.narration.split())) for s in scenes]
    total_script_words = sum(counts)
    out = []
    cum_words = 0
    prev_end = 0.0

    for i, scene in enumerate(scenes):
        start_sec = prev_end
        cum_words += counts[i]
        if i == len(scenes) - 1 or not words:
            end_sec = total_dur if i == len(scenes) - 1 else round(total_dur * (cum_words / total_script_words), 3)
        else:
            est_idx = min(len(words) - 1, max(0, round((cum_words / total_script_words) * len(words)) - 1))
            best_idx = est_idx
            for offset in range(0, 4):
                for cand in (est_idx + offset, est_idx - offset):
                    if 0 <= cand < len(words) and words[cand]["word"].endswith((".", "!", "?")):
                        best_idx = cand
                        break
                else:
                    continue
                break
            end_sec = max(start_sec + 1.0, words[best_idx]["end"] + 0.08)

        d = scene.model_dump()
        d["svg_markup"] = clean_svg(scene.svg_markup)
        d["start_sec"] = round(start_sec, 3)
        d["duration_sec"] = round(max(1.0, end_sec - start_sec), 3)
        out.append(d)
        prev_end = end_sec
    return out


def build_video_plan(topic: str):
    for d in [TEMP_DIR, VOICEOVER_OUT.parent, VIDEO_DATA_PATH.parent, MODELS_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    available_glb = [p.name for p in MODELS_DIR.glob("*.glb")]
    print("1. Merancang storyboard & ilustrasi vektor dengan Gemini...")
    script = generate_script(topic, available_glb)

    full_narration = " ".join(s.narration.strip() for s in script.scenes)
    print("2. Membuat voiceover penuh (1 panggilan)...")
    synth_full_audio(full_narration, VOICEOVER_OUT)
    total_dur = get_audio_duration(VOICEOVER_OUT)

    print("3. Mengekstrak subtitle & menyinkronkan adegan...")
    words = extract_word_timestamps(VOICEOVER_OUT)
    scenes_output = align_scenes(script.scenes, words, total_dur)

    plan = {
        "title": script.title,
        "has_audio": True,
        "total_duration_sec": round(total_dur + 0.4, 2),
        "scenes": scenes_output,
        "words": words,
    }
    with open(VIDEO_DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    print("Selesai! Siap dirender.")


if __name__ == "__main__":
    topik = input("Masukkan topik video: ")
    build_video_plan(topik)