import argparse
import json
import os
import re
import urllib.request
from typing import List, Literal
from google.genai import types
from pydantic import BaseModel, Field
from config import DATA_DIR, get_gemini_client, load_keys


class AnimeSceneItem(BaseModel):
    text: str = Field(description="1 kalimat narasi bahasa Indonesia natural")
    highlight: List[str] = Field(description="2-4 kata kunci dari kalimat")
    scene_group: int = Field(description="Nomor adegan 0, 1, 2, ... berurutan (1-2 kalimat per adegan)")
    background_prompt: str = Field(
        description="Deskripsi latar belakang anime KOSONG tanpa orang/tokoh dalam bahasa Inggris (misal: 'empty modern university lecture hall with warm sunset window light')"
    )
    character_action: str = Field(
        description="Pose dan ekspresi tokoh utama untuk adegan ini dalam bahasa Inggris (misal: 'smiling confidently, adjusting glasses, pointing hand up'), atau tulis 'none' jika adegan fokus objek/pemandangan tanpa tokoh"
    )
    char_motion: Literal["slide_left", "slide_right", "pop_center", "shake_shock", "zoom_closeup"]
    anime_fx: Literal["none", "speed_lines", "sakura", "spark"]
    pill_label: str = Field(description="Judul kapsul singkat maks 3 kata HURUF KAPITAL tanpa emoji")


class AnimeScript(BaseModel):
    title: str
    character_bible: str = Field(
        description="Deskripsi tetap ciri fisik & baju 1 tokoh utama anime dalam bahasa Inggris agar konsisten di semua adegan (contoh: 'young Indonesian male student, messy black hair, round black glasses, navy casual blazer over white shirt')"
    )
    sentences: List[AnimeSceneItem] = Field(description="Buat 10-12 kalimat (~45 detik) dalam 6-7 scene_group")


def pilih_topik(auto: bool) -> str:
    ideas_file = DATA_DIR / "1_ideas.json"
    if ideas_file.exists():
        data = json.loads(ideas_file.read_text(encoding="utf-8"))
        selected = data.get("selected_idea")
        ideas = data.get("ideas", [])
        if auto and selected:
            print(f"-> Mode Otomatis memilih ide: {selected['judul_shorts']}")
            return f"{selected['judul_shorts']} | Hook: {selected['hook_3_detik']} | Sudut: {selected['sudut_pandang']}"
        if ideas:
            print("\n=== PILIH IDE DARI AGEN 1 ===")
            for item in ideas:
                print(f"[{item['no']}] {item['judul_shorts']}")
            pilihan = input("\nKetik nomor (1-3), Enter = otomatis, atau ketik topik baru: ").strip()
            if not pilihan and selected:
                return f"{selected['judul_shorts']} | Hook: {selected['hook_3_detik']} | Sudut: {selected['sudut_pandang']}"
            if pilihan.isdigit():
                for item in ideas:
                    if item["no"] == int(pilihan):
                        return f"{item['judul_shorts']} | Hook: {item['hook_3_detik']} | Sudut: {item['sudut_pandang']}"
            if pilihan:
                return pilihan
    return input("Masukkan topik video: ").strip()


def buat_naskah(topic: str) -> dict:
    system_prompt = """
    Kamu sutradara anime pendek edukasi (gaya Anime Visual Novel / Shonen Explainer).
    Aturan WAJIB:
    - Tentukan 1 'character_bible' yang konsisten untuk tokoh utama di seluruh video.
    - Pisahkan antara 'background_prompt' (WAJIB ruangan/lingkungan KOSONG tanpa manusia!) dan 'character_action' (ekspresi & pose tokoh utama saja, atau 'none' di 1-2 adegan konsep murni).
    - Gunakan 'speed_lines' dan 'shake_shock' di momen kaget/hook/fakta mengejutkan!
    - pill_label maks 3 kata, huruf kapital, TANPA emoji.
    """
    prompt_user = f"Buatkan skrip anime multi-layer untuk topik: {topic}"

    if os.environ.get("OPENROUTER_API_KEY"):
        hint = '\nBalas HANYA JSON: {"title":"...","character_bible":"...","sentences":[{"text":"...","highlight":["..."],"scene_group":0,"background_prompt":"...","character_action":"...","char_motion":"slide_left","anime_fx":"speed_lines","pill_label":"..."}]}'
        try:
            print("-> Agen Naskah memakai OpenRouter...")
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=json.dumps({"model": "openrouter/free", "messages": [{"role": "system", "content": system_prompt + hint}, {"role": "user", "content": prompt_user}]}).encode("utf-8"),
                headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
                raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
                return AnimeScript.model_validate_json(raw).model_dump()
        except Exception as e:
            print(f"-> OpenRouter dilewati ({e})")

    client = get_gemini_client("KEY_AGEN_NASKAH")
    for m in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen"]:
        try:
            print(f"-> Agen Naskah Anime memakai Gemini ({m})...")
            resp = client.models.generate_content(
                model=m,
                contents=prompt_user,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=AnimeScript,
                ),
            )
            return AnimeScript.model_validate_json(resp.text).model_dump()
        except Exception as e:
            print(f"-> {m} dilewati ({e})")
    raise RuntimeError("Agen Naskah gagal.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto", action="store_true")
    args = parser.parse_args()

    load_keys()
    data = buat_naskah(pilih_topik(args.auto))
    (DATA_DIR / "2_script.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== NASKAH ANIME JADI: {data['title']} ===")
    print(f"Tokoh Utama: {data['character_bible']}")