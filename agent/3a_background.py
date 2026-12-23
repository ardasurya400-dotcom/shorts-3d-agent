import argparse
import base64
import json
import os
import urllib.request
from pathlib import Path
from config import ASSETS_DIR, DATA_DIR, load_keys


def generate_bg(prompt: str, out_path: Path):
    cf_acc = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    cf_tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not cf_acc or not cf_tok or "TEMPEL_" in cf_acc:
        raise SystemExit("ERROR: Isi CLOUDFLARE_ACCOUNT_ID & CLOUDFLARE_API_TOKEN di agent/keys.env!")

    full = (
        "High quality modern Japanese anime background art, Makoto Shinkai and Kyoto Animation style, "
        "rich detailed environment, atmospheric lighting, vibrant anime colors, "
        f"EMPTY scenery, NO people, NO characters, NO humans, NO text, NO watermark: {prompt}"
    )
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/black-forest-labs/flux-1-schnell",
        data=json.dumps({"prompt": full, "steps": 4}).encode("utf-8"),
        headers={"Authorization": f"Bearer {cf_tok}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.loads(r.read().decode("utf-8"))
        out_path.write_bytes(base64.b64decode(res["result"]["image"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fix", action="store_true", help="Hanya perbaiki latar yang ditolak Agen QA")
    args = parser.parse_args()

    load_keys()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if args.fix:
        fb_file = DATA_DIR / "qa_feedback.json"
        if not fb_file.exists():
            raise SystemExit("Tidak ada file qa_feedback.json.")
        fb = json.loads(fb_file.read_text(encoding="utf-8"))
        for item in fb.get("bad_bgs", [])[:2]:
            idx = item["idx"]
            print(f"-> [Revisi Latar] 3a_background menggambar ulang bg_{idx}.png...")
            generate_bg(item["improved_bg_prompt"], ASSETS_DIR / f"bg_{idx}.png")
    else:
        for old in ASSETS_DIR.glob("bg_*.*"):
            old.unlink()
        script = json.loads((DATA_DIR / "2_script.json").read_text(encoding="utf-8"))
        seen = {}
        for s in script["sentences"]:
            gid = s["scene_group"]
            if gid not in seen:
                seen[gid] = s["background_prompt"]
        for idx, gid in enumerate(sorted(seen.keys())):
            print(f"-> Agen Latar Belakang membuat bg_{idx}.png...")
            generate_bg(seen[gid], ASSETS_DIR / f"bg_{idx}.png")
        print("Semua latar belakang anime selesai!")