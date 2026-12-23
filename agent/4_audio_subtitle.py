import argparse
import json
import os
import subprocess
import urllib.request
import wave
from pathlib import Path
from typing import List

import numpy as np
from faster_whisper import WhisperModel
from google.genai import types
from gtts import gTTS
from config import (
    DATA_DIR,
    TEMP_DIR,
    VIDEO_DATA_PATH,
    VIDEO_STUDIO_DIR,
    VOICEOVER_OUT,
    get_gemini_client,
    load_keys,
)


def synth_full_audio(full_text: str, mp3_out: Path):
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
                raw_mp3 = mp3_out.with_suffix(".el.mp3")
                raw_mp3.write_bytes(r.read())
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_mp3), "-ar", "24000", "-ac", "1", "-b:a", "128k", str(mp3_out)], check=True)
                return
        except Exception as e:
            print(f"-> ElevenLabs gagal ({e}), pindah ke Gemini TTS...")

    tts_client = get_gemini_client("KEY_AGEN_SUARA", api_version="v1beta")
    raw_wav = mp3_out.with_suffix(".wav")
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
                    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_wav), "-ar", "24000", "-ac", "1", "-b:a", "128k", str(mp3_out)], check=True)
                    return
        except Exception as e:
            print(f"-> {tts_model} dilewati ({e})")

    raw_mp3 = mp3_out.with_suffix(".raw.mp3")
    gTTS(text=full_text, lang="id").save(str(raw_mp3))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_mp3), "-filter:a", "atempo=1.12", "-ar", "24000", "-ac", "1", "-b:a", "128k", str(mp3_out)], check=True)


def get_audio_duration(file_path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(file_path)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def extract_word_timestamps(audio_path: Path, prompt_hint: str) -> List[dict]:
    res = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(audio_path), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
        capture_output=True, check=True,
    )
    audio_np = np.frombuffer(res.stdout, np.int16).astype(np.float32) / 32768.0
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_np, language="id", word_timestamps=True, initial_prompt=prompt_hint)
    words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    return words


def align_scenes(scenes: List[dict], words: List[dict], total_dur: float) -> List[dict]:
    counts = [max(1, len(s["narration"].split())) for s in scenes]
    total_script_words = sum(counts)
    cum_words, prev_end = 0, 0.0

    for i, s in enumerate(scenes):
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

        s["start_sec"] = round(start_sec, 3)
        s["duration_sec"] = round(max(1.0, end_sec - start_sec), 3)
        prev_end = end_sec
    return scenes


def save_history(title: str):
    hist_file = DATA_DIR / "history.json"
    hist = json.loads(hist_file.read_text(encoding="utf-8")) if hist_file.exists() else []
    if title not in hist:
        hist.append(title)
        hist_file.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()

    load_keys()
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    VOICEOVER_OUT.parent.mkdir(parents=True, exist_ok=True)
    VIDEO_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

    visual_file = DATA_DIR / "3_visual.json"
    if not visual_file.exists():
        raise SystemExit("ERROR: Jalankan dulu agent/3_visual.py!")

    data = json.loads(visual_file.read_text(encoding="utf-8"))
    full_narration = " ".join(s["narration"].strip() for s in data["scenes"])

    synth_full_audio(full_narration, VOICEOVER_OUT)
    total_dur = get_audio_duration(VOICEOVER_OUT)

    print("-> Mengekstrak subtitle bebas typo (Whisper + initial_prompt)...")
    words = extract_word_timestamps(VOICEOVER_OUT, full_narration)
    data["scenes"] = align_scenes(data["scenes"], words, total_dur)

    plan = {
        "title": data["title"],
        "channel_name": os.environ.get("CHANNEL_NAME", "STORY Q"),
        "has_audio": True,
        "total_duration_sec": round(total_dur + 0.4, 2),
        "scenes": data["scenes"],
        "words": words,
    }
    VIDEO_DATA_PATH.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    save_history(data["title"])

    if args.render:
        print("-> Merender MP4 Remotion...")
        subprocess.run(
            ["npx", "remotion", "render", "ShortsExplainer", "out/hasil_storyq.mp4", "--concurrency=1"],
            cwd=str(VIDEO_STUDIO_DIR),
            check=True,
        )
        print("Selesai! Video tersimpan di: video-studio/out/hasil_storyq.mp4")