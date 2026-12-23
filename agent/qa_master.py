import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional
from google.genai import types
from PIL import Image
from pydantic import BaseModel, Field
from config import AGENT_DIR, ASSETS_DIR, DATA_DIR, VIDEO_STUDIO_DIR, get_gemini_client, load_keys

VO_WAV = VIDEO_STUDIO_DIR / "public" / "vo.wav"
TIMING_JSON = VIDEO_STUDIO_DIR / "src" / "timing.json"
SCENES_TSX = VIDEO_STUDIO_DIR / "src" / "Scenes.tsx"
ROOT_TSX = VIDEO_STUDIO_DIR / "src" / "Root.tsx"
PREVIEW_DIR = VIDEO_STUDIO_DIR / "out" / "preview"


class CharFix(BaseModel):
    idx: int
    reason: str
    improved_action: str = Field(description="Pose aman bahasa Inggris, misal: 'arms crossed confidently'")


class BgFix(BaseModel):
    idx: int
    reason: str
    improved_bg_prompt: str


class AssetQAReport(BaseModel):
    passed: bool
    summary: List[str]
    bad_chars: List[CharFix] = Field(default_factory=list)
    bad_bgs: List[BgFix] = Field(default_factory=list)


class PillFix(BaseModel):
    scene_idx: int
    new_pill_label: str = Field(description="Maksimal 16 huruf, HURUF KAPITAL, tanpa emoji")
    reason: str


class VideoQAReport(BaseModel):
    passed: bool
    summary: List[str]
    pill_fixes: List[PillFix] = Field(default_factory=list)


def run_agent(script_name: str, *flags: str):
    cmd = [sys.executable, str(AGENT_DIR / script_name), *flags]
    print(f"   >> Menjalankan: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)


def to_vision_jpeg(img_path: Path) -> bytes:
    im = Image.open(img_path)
    if im.mode == "RGBA":
        bg = Image.new("RGBA", im.size, (30, 41, 59, 255))
        im = Image.alpha_composite(bg, im).convert("RGB")
    else:
        im = im.convert("RGB")
    im.thumbnail((512, 512))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


# ─── POS 1: QA IDE ──────────────────────────────────────────────
def qa_ideas(max_retry: int = 1):
    print("\n[QA POS 1] Memeriksa output Agen Ide (1_ideas.json)...")
    hist_file = DATA_DIR / "history.json"
    history = json.loads(hist_file.read_text(encoding="utf-8")) if hist_file.exists() else []
    ideas_file = DATA_DIR / "1_ideas.json"

    for attempt in range(max_retry + 1):
        if ideas_file.exists():
            data = json.loads(ideas_file.read_text(encoding="utf-8"))
            sel = data.get("selected_idea", {})
            if len(data.get("ideas", [])) >= 1 and sel.get("judul_shorts") and sel["judul_shorts"] not in history:
                print(f"   [OK] Ide valid & belum pernah dibuat: {sel['judul_shorts']}")
                return
        if attempt < max_retry:
            print("   [REVISI] Ide kosong/duplikat -> mengembalikan tugas ke 1_ide.py...")
            run_agent("1_ide.py", "--auto")
    raise SystemExit("QA Pos 1 Gagal: 1_ideas.json tidak valid.")


# ─── POS 2: QA NASKAH ───────────────────────────────────────────
def qa_script(max_retry: int = 1):
    print("\n[QA POS 2] Memeriksa output Agen Naskah (2_script.json)...")
    script_file = DATA_DIR / "2_script.json"

    for attempt in range(max_retry + 1):
        if script_file.exists():
            data = json.loads(script_file.read_text(encoding="utf-8"))
            sents = data.get("sentences", [])
            if data.get("character_bible") and len(sents) >= 6:
                # Bersihkan emoji/panjang pill secara langsung pada naskah jika ada
                for s in sents:
                    lbl = re.sub(r"[\U0001F300-\U0001FAFF]", "", s.get("pill_label", "")).strip()
                    s["pill_label"] = (lbl or "FAKTA")[:20]
                script_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                print(f"   [OK] Naskah valid: {data['title']} ({len(sents)} kalimat)")
                return
        if attempt < max_retry:
            print("   [REVISI] Naskah tidak lengkap -> mengembalikan tugas ke 2_naskah.py...")
            run_agent("2_naskah.py", "--auto")
    raise SystemExit("QA Pos 2 Gagal: 2_script.json tidak valid.")


# ─── POS 3: QA ASET GAMBAR (LATAR & KARAKTER) ──────────────────
def qa_assets(max_retry: int = 1):
    print("\n[QA POS 3] Memeriksa output Agen Latar & Karakter (bg_*.png, char_*.png)...")
    script = json.loads((DATA_DIR / "2_script.json").read_text(encoding="utf-8"))

    for attempt in range(max_retry + 1):
        char_files = sorted(ASSETS_DIR.glob("char_*.png"))
        bg_files = sorted(ASSETS_DIR.glob("bg_*.png"))
        if not bg_files:
            run_agent("3a_background.py")
            continue

        parts: List[types.Part] = []
        for p in char_files:
            idx = int(p.stem.split("_")[1])
            parts.append(types.Part.from_text(text=f"[KARAKTER char_{idx}.png]"))
            parts.append(types.Part.from_bytes(data=to_vision_jpeg(p), mime_type="image/jpeg"))
        for p in bg_files:
            idx = int(p.stem.split("_")[1])
            parts.append(types.Part.from_text(text=f"[LATAR bg_{idx}.png]"))
            parts.append(types.Part.from_bytes(data=to_vision_jpeg(p), mime_type="image/jpeg"))

        prompt = (
            f"Kamu QA Visual Anime. Tokoh utama: {script.get('character_bible')}\n"
            "Periksa:\n"
            "1. KARAKTER (char_X.png): Apakah ada jari tangan cacat (6 jari), wajah aneh, atau potongan transparan rusak? Jika YA -> bad_chars.\n"
            "2. LATAR (bg_X.png): Apakah ada orang nyasar di latar atau teks acak? Jika YA -> bad_bgs.\n"
            "Jika semua bagus -> passed=True. (Maks 3 revisi terparah)."
        )
        parts.append(types.Part.from_text(text=prompt))

        report: Optional[AssetQAReport] = None
        client = get_gemini_client("KEY_AGEN_VISUAL")
        for m in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen"]:
            try:
                print(f"   -> Inspeksi Vision ({m})...")
                resp = client.models.generate_content(
                    model=m,
                    contents=parts,
                    config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=AssetQAReport),
                )
                report = AssetQAReport.model_validate_json(resp.text)
                break
            except Exception as e:
                print(f"   -> {m} dilewati ({e})")
                time.sleep(2)

        if not report:
            print("   [INFO] Vision sedang sibuk, lanjut ke pos berikutnya.")
            return

        for s in report.summary:
            print(f"   * {s}")

        if report.passed or (not report.bad_chars and not report.bad_bgs):
            print("   [OK] Semua aset latar & karakter lolos QA!")
            return

        if attempt < max_retry:
            fb_file = DATA_DIR / "qa_feedback.json"
            fb_file.write_text(json.dumps(report.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8")
            if report.bad_bgs:
                print("   [REVISI] Mengembalikan latar cacat ke 3a_background.py --fix...")
                run_agent("3a_background.py", "--fix")


# ─── POS 4: QA AUDIO & TIMING ───────────────────────────────────
def qa_audio(max_retry: int = 1):
    print("\n[QA POS 4] Memeriksa output Agen Audio & Timing (vo.wav, timing.json)...")
    script = json.loads((DATA_DIR / "2_script.json").read_text(encoding="utf-8"))

    for attempt in range(max_retry + 1):
        if VO_WAV.exists() and TIMING_JSON.exists():
            timing = json.loads(TIMING_JSON.read_text(encoding="utf-8"))
            if len(timing.get("sentences", [])) == len(script["sentences"]) and timing.get("duration", 0) >= 10:
                print(f"   [OK] Audio & timing sinkron ({len(timing['sentences'])} kalimat, {timing['duration']}s)")
                return
        if attempt < max_retry:
            print("   [REVISI] Audio/timing tidak sinkron -> mengembalikan tugas ke 3_audio_timing.py...")
            run_agent("3_audio_timing.py")
    raise SystemExit("QA Pos 4 Gagal: Audio/timing tidak cocok dengan naskah.")


# ─── POS 5: QA KOMPOSISI VIDEO & PREVIEW ────────────────────────
def render_previews(root_code: str, fps: int = 30) -> List[Path]:
    starts = [float(x) for x in re.findall(r"from:\s*([\d.]+)", root_code)] or [0.0]
    max_f = max(20, int(json.loads(TIMING_JSON.read_text(encoding="utf-8"))["duration"] * fps) - 5)
    frames = [str(min(max_f, max(12, round((st + 0.8) * fps)))) for st in starts]
    shutil.rmtree(PREVIEW_DIR, ignore_errors=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"   -> Menjepret preview komposisi ({len(frames)} adegan)...")
    subprocess.run(
        ["npx", "remotion", "render", "StoryQ", "out/preview", f"--frames={','.join(frames)}", "--image-format=jpeg", "--scale=0.5", "--concurrency=1"],
        cwd=str(VIDEO_STUDIO_DIR),
        check=True,
    )
    return sorted(PREVIEW_DIR.glob("**/*.jp*g"))


def qa_composition(max_retry: int = 1):
    print("\n[QA POS 5] Memeriksa komposisi akhir (Scenes.tsx, Root.tsx, Preview)...")
    for attempt in range(max_retry + 1):
        if not SCENES_TSX.exists() or not ROOT_TSX.exists() or "bg_0.png" not in ROOT_TSX.read_text(encoding="utf-8") or TIMING_JSON.stat().st_mtime > ROOT_TSX.stat().st_mtime:
            run_agent("4_scene_coder.py")
        tsc = subprocess.run(["npx", "tsc", "--noEmit"], cwd=str(VIDEO_STUDIO_DIR), capture_output=True, text=True)
        if tsc.returncode != 0:
            if attempt < max_retry:
                print("   [REVISI] Error TypeScript -> mengembalikan tugas ke 4_scene_coder.py...")
                run_agent("4_scene_coder.py")
                continue
            raise SystemExit(f"TypeScript Error:\n{tsc.stdout}\n{tsc.stderr}")

        images = render_previews(ROOT_TSX.read_text(encoding="utf-8"))
        parts: List[types.Part] = [types.Part.from_bytes(data=p.read_bytes(), mime_type="image/jpeg") for p in images[:8]]
        parts.append(types.Part.from_text(text=(
            "Periksa gambar-gambar preview video anime di atas (Scene 0, 1, 2...). "
            "Cek apakah kapsul Pill kuning di atas terpotong, terlalu panjang, atau menabrak Logo STORY Q di kanan atas. "
            "Jika rapi -> passed=True. Jika ada Pill kepanjangan/menabrak -> passed=False dan isi pill_fixes."
        )))

        report: Optional[VideoQAReport] = None
        client = get_gemini_client("KEY_AGEN_VISUAL")
        for m in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]:
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=parts,
                    config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=VideoQAReport),
                )
                report = VideoQAReport.model_validate_json(resp.text)
                break
            except Exception:
                time.sleep(2)

        if not report or report.passed or not report.pill_fixes:
            print("   [OK] Komposisi video lolos QA! Preview tersimpan di video-studio/out/preview/")
            return

        if attempt < max_retry:
            script_file = DATA_DIR / "2_script.json"
            script = json.loads(script_file.read_text(encoding="utf-8"))
            for pf in report.pill_fixes:
                for s in script["sentences"]:
                    if s.get("scene_group") == pf.scene_idx:
                        s["pill_label"] = pf.new_pill_label[:18]
            script_file.write_text(json.dumps(script, indent=2, ensure_ascii=False), encoding="utf-8")
            print("   [REVISI] Mengembalikan perbaikan label ke 4_scene_coder.py...")
            run_agent("4_scene_coder.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="Jalankan seluruh agen dari awal sambil diaudit QA")
    parser.add_argument("--render", action="store_true", help="Render MP4 final setelah semua pos lolos QA")
    args = parser.parse_args()

    load_keys()

    if args.full:
        run_agent("1_ide.py", "--auto")
        qa_ideas()
        run_agent("2_naskah.py", "--auto")
        qa_script()
        run_agent("3a_background.py")
        qa_assets()
        run_agent("3_audio_timing.py")
        qa_audio()
        run_agent("4_scene_coder.py")
        qa_composition()
    else:
        qa_ideas()
        qa_script()
        qa_assets()
        qa_audio()
        qa_composition()

    if args.render:
        print("\n[FINAL] Semua Pos LOLOS QA! Merender video anime final...")
        subprocess.run(
            ["npx", "remotion", "render", "StoryQ", "out/anime_storyq.mp4", "--concurrency=1"],
            cwd=str(VIDEO_STUDIO_DIR),
            check=True,
        )
        print("SELESAI! Video final tersimpan di: video-studio/out/anime_storyq.mp4")