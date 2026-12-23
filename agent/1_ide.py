import argparse
import json
import os
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import List
from google.genai import types
from pydantic import BaseModel, Field
from config import DATA_DIR, get_gemini_client, load_keys


class IdeaItem(BaseModel):
    no: int
    judul_shorts: str = Field(description="Judul memancing rasa ingin tahu, maks 60 karakter")
    hook_3_detik: str = Field(description="Kalimat pembuka tajam 3 detik pertama")
    sudut_pandang: str = Field(description="Fakta unik & analogi visual hasil riset")


class IdeaList(BaseModel):
    niche: str
    best_idea_no: int = Field(description="Nomor ide (1-3) yang paling kuat & viral")
    ideas: List[IdeaItem] = Field(description="Tepat 3 ide video Shorts hasil riset")


def load_history() -> List[str]:
    hist_file = DATA_DIR / "history.json"
    if hist_file.exists():
        return json.loads(hist_file.read_text(encoding="utf-8"))
    return []


def fetch_news_headlines(niche: str) -> str:
    try:
        q = urllib.parse.quote(niche)
        url = f"https://news.google.com/rss/search?q={q}&hl=id&gl=ID&ceid=ID:id"
        req = urllib.request.Request(url, headers={"User-Agent": "ShortsResearchAgent/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            root = ET.fromstring(r.read())
        titles = [item.findtext("title") for item in root.findall("./channel/item")[:8] if item.findtext("title")]
        return "\n".join(f"- {t}" for t in titles)
    except Exception:
        return ""


def riset_web_gemini(niche: str, used_titles: List[str]) -> str:
    client = get_gemini_client("KEY_AGEN_IDE")
    news_context = fetch_news_headlines(niche)
    hindari = ", ".join(used_titles[-20:]) if used_titles else "belum ada"

    prompt = (
        f"Lakukan riset web untuk menemukan 3 fakta menarik, tren terbaru, atau fenomena mengejutkan "
        f"di bidang '{niche}' yang cocok dibuat video YouTube Shorts edukasi bergaya @elevenbyte.id.\n"
        f"Referensi berita terbaru:\n{news_context}\n\n"
        f"JANGAN ulangi topik yang mirip dengan daftar ini: {hindari}.\n"
        "Berikan ringkasan fakta akurat beserta angka/detail menariknya."
    )
    for model_name in ["gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.6-flash"]:
        try:
            print(f"-> Agen Riset mencari di Google Search ({model_name})...")
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=[types.Tool(google_search=types.GoogleSearch())]
                ),
            )
            if resp.text:
                return resp.text
        except Exception as e:
            print(f"-> Riset {model_name} dilewati ({e})")
    return news_context or f"Fakta unik dan mengejutkan tentang {niche}"


def format_ke_json(niche: str, hasil_riset: str) -> dict:
    if os.environ.get("GROQ_API_KEY"):
        print("-> Merangkum hasil riset memakai Groq...")
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps({
                "model": "openai/gpt-oss-20b",
                "messages": [{
                    "role": "user",
                    "content": (
                        f"Dari hasil riset ini:\n{hasil_riset}\n\n"
                        f"Buat 3 ide YouTube Shorts untuk niche '{niche}'. Balas HANYA JSON valid: "
                        '{"niche":"...","best_idea_no":1,"ideas":[{"no":1,"judul_shorts":"...","hook_3_detik":"...","sudut_pandang":"..."}]}'
                    ),
                }],
                "response_format": {"type": "json_object"},
            }).encode("utf-8"),
            headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            res = json.loads(r.read().decode("utf-8"))
            return json.loads(res["choices"][0]["message"]["content"])

    client = get_gemini_client("KEY_AGEN_IDE")
    for model_name in ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash"]:
        try:
            print(f"-> Menyusun 3 ide terstruktur ({model_name})...")
            resp = client.models.generate_content(
                model=model_name,
                contents=f"Ubah hasil riset berikut menjadi 3 ide Shorts terbaik untuk niche '{niche}':\n\n{hasil_riset}",
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=IdeaList,
                ),
            )
            return IdeaList.model_validate_json(resp.text).model_dump()
        except Exception as e:
            print(f"-> Format {model_name} dilewati ({e})")
    raise RuntimeError("Gagal memformat ide.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto", action="store_true", help="Jalankan otomatis tanpa bertanya input")
    args = parser.parse_args()

    load_keys()
    default_niche = os.environ.get("DEFAULT_NICHE", "Fakta sains dan teknologi dunia")
    niche = default_niche if args.auto else (input(f"Tema/niche (Enter = '{default_niche}'): ").strip() or default_niche)

    used_titles = load_history()
    hasil_riset = riset_web_gemini(niche, used_titles)
    data = format_ke_json(niche, hasil_riset)

    data["ideas"] = data["ideas"][:3]; best_no = data.get("best_idea_no", 1)
    selected = next((i for i in data["ideas"] if i["no"] == best_no), data["ideas"][0])
    data["selected_idea"] = selected

    out_file = DATA_DIR / "1_ideas.json"
    out_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== HASIL RISET 3 IDE SHORTS ===")
    for item in data["ideas"]:
        tanda = " <-- DIPILIH OTOMATIS" if item["no"] == selected["no"] else ""
        print(f"\n[{item['no']}] {item['judul_shorts']}{tanda}")
        print(f"    Hook : {item['hook_3_detik']}")
        print(f"    Sudut: {item['sudut_pandang']}")