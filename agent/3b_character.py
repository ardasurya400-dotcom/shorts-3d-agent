import argparse
import base64
import io
import json
import os
import urllib.request
from pathlib import Path
from PIL import Image
from rembg import new_session, remove
from config import ASSETS_DIR, DATA_DIR, load_keys


def get_anime_session():
    try:
        return new_session("isnet-anime")
    except Exception:
        return new_session("u2net")


def generate_char_cutout(char_bible: str, action: str, out_path: Path, session):
    cf_acc = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    cf_tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not cf_acc or not cf_tok or "TEMPEL_" in cf_acc:
        raise SystemExit("ERROR: Isi CLOUDFLARE_ACCOUNT_ID & CLOUDFLARE_API_TOKEN di agent/keys.env!")

    full = (
        f"Solo anime character sprite, {char_bible}, {action}, "
        "anatomically correct hands with 5 fingers, symmetrical anime eyes, "
        "modern cel-shaded Japanese anime style, clean crisp black lineart, vibrant colors, "
        "upper body portrait centered, completely flat pure solid white #FFFFFF background, "
        "NO scenery, NO background objects, NO text"
    )
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/black-forest-labs/flux-1-schnell",
        data=json.dumps({"prompt": full, "steps": 4}).encode("utf-8"),
        headers={"Authorization": f"Bearer {cf_tok}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        raw_bytes = base64.b64decode(json.loads(r.read().decode("utf-8"))["result"]["image"])

    img = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    cutout = remove(img, session=session)
    cutout.save(out_path, format="PNG")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fix", action="store_true", help="Hanya perbaiki karakter yang ditolak Agen QA")
    args = parser.parse_args()

    load_keys()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    script = json.loads((DATA_DIR / "2_script.json").read_text(encoding="utf-8"))
    char_bible = script["character_bible"]

    if args.fix:
        fb_file = DATA_DIR / "qa_feedback.json"
        if not fb_file.exists():
            raise SystemExit("Tidak ada file qa_feedback.json.")
        fb = json.loads(fb_file.read_text(encoding="utf-8"))
        bad_chars = fb.get("bad_chars", [])[:3]
        if bad_chars:
            session = get_anime_session()
            for item in bad_chars:
                idx = item["idx"]
                print(f"-> [Revisi Karakter] 3b_character membuat ulang char_{idx}.png ({item['improved_action']})...")
                generate_char_cutout(char_bible, item["improved_action"], ASSETS_DIR / f"char_{idx}.png", session)
    else:
        for old in ASSETS_DIR.glob("char_*.*"):
            old.unlink()
        seen = {}
        for s in script["sentences"]:
            gid = s["scene_group"]
            if gid not in seen:
                seen[gid] = s["character_action"]

        print("-> Memuat model pemotong karakter anime (isnet-anime)...")
        session = get_anime_session()
        for idx, gid in enumerate(sorted(seen.keys())):
            act = seen[gid].strip()
            if not act or act.lower() == "none":
                print(f"-> Adegan {idx}: tanpa karakter (fokus latar).")
                continue
            print(f"-> Agen Karakter membuat & memotong transparan char_{idx}.png...")
            generate_char_cutout(char_bible, act, ASSETS_DIR / f"char_{idx}.png", session)
        print("Semua karakter anime transparan selesai!")