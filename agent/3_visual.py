import json
import re
from typing import List, Literal, Optional
from google.genai import types
from pydantic import BaseModel, Field
from config import DATA_DIR, get_gemini_client, load_keys


class StoryPulse(BaseModel):
    x: int = Field(description="Koordinat X (80-460)")
    y: int = Field(description="Koordinat Y (220-700)")
    color: str = Field(description="#F97316 atau #38BDF8")
    delay_sec: float


class StoryCallout(BaseModel):
    label: str = Field(description="Teks label singkat 1-2 kata")
    target_x: int
    target_y: int
    label_x: int
    label_y: int
    delay_sec: float


class ActorMove(BaseModel):
    from_x: int
    from_y: int
    to_x: int
    to_y: int
    hop_height: int = Field(description="0 jika meluncur lurus, 35 jika melompat")
    start_sec: float
    end_sec: float


class CameraFocus(BaseModel):
    start_scale: float = Field(description="1.0 sampai 1.2")
    end_scale: float = Field(description="1.1 sampai 1.45")
    focus_x: int = Field(description="170-370")
    focus_y: int = Field(description="280-660")


class TimelineNode(BaseModel):
    label: str
    color: Literal["orange", "cyan"]
    delay_sec: float


class SceneDirection(BaseModel):
    scene_id: int
    svg_scene: str = Field(
        description=(
            "SVG lengkap full-canvas <svg viewBox='0 0 540 960'>...</svg> bergaya kartun vektor cel-shaded "
            "dengan GARIS TEPI TEBAL gelap (stroke='#0F172A' stroke-width='3.5'). "
            "Gunakan grup <g id='bg-props'> (properti meja/grid pinggir), <g id='main-subject'> (objek utama besar di area x=120..420, y=220..680), "
            "<g id='signal-lines'> (garis putus-putus/petir), dan jika ada objek bergerak buat <g id='actor-moving'> yang digambar berpusat di titik (0,0)!"
        )
    )
    camera: CameraFocus
    pulses: Optional[List[StoryPulse]] = None
    callouts: Optional[List[StoryCallout]] = None
    actor_move: Optional[ActorMove] = None
    timeline_nodes: Optional[List[TimelineNode]] = None


class VisualDirectionBatch(BaseModel):
    directions: List[SceneDirection]


SVG_STYLE = (
    "<style>"
    "#actor-moving{transform:translate(var(--ax,270px),var(--ay,480px)) scale(var(--ascale,1));}"
    "#bg-props{transform:translateY(var(--bob,0px));}"
    "#signal-lines path,#signal-lines line{stroke-dasharray:500;stroke-dashoffset:var(--draw,500);}"
    "</style>"
)


def clean_full_svg(svg: str) -> str:
    svg = re.sub(r"<script.*?</script>", "", svg, flags=re.DOTALL | re.IGNORECASE)
    return re.sub(
        r"<svg\b([^>]*)>",
        lambda m: '<svg style="width:100%;height:100%" '
        + re.sub(r'\s*(width|height|style)=["\'][^"\']*["\']', "", m.group(1))
        + f">{SVG_STYLE}",
        svg,
        count=1,
    )


def direct_visuals(scenes: List[dict]) -> dict:
    prompt = (
        "Kamu adalah motion designer video STORY Q.\n"
        "Untuk setiap adegan berikut, buatkan ilustrasi SVG full-canvas viewBox='0 0 540 960' yang RAPI, BERWARNA, dan BERGARIS TEPI TEBAL (stroke='#0F172A' stroke-width='3.5'), plus koordinat kamera, riak sentuhan (pulses), dan label callout:\n"
        f"{json.dumps(scenes, ensure_ascii=False)}\n\n"
        "ATURAN PENTING:\n"
        "- Area aman objek utama: x antara 90..450, y antara 190..720 (jangan taruh di paling atas y<140 atau paling bawah y>780).\n"
        "- Jika ada objek bergerak (actor_move), gambar <g id='actor-moving'> berpusat di koordinat (0,0) (misal radius 25px sekitar 0,0) karena posisinya digerakkan otomatis dari (from_x,from_y) ke (to_x,to_y)!\n"
        "- Untuk adegan diagram otak/sistem (deep_navy/grid_blueprint), isi 'timeline_nodes' (3-4 node berurutan).\n"
        "- JANGAN gunakan <text> di dalam SVG."
    )
    client = get_gemini_client("KEY_AGEN_VISUAL")
    for model_name in ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash"]:
        try:
            print(f"-> Agen Visual merancang panggung full-canvas ({model_name})...")
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=VisualDirectionBatch,
                ),
            )
            batch = VisualDirectionBatch.model_validate_json(resp.text)
            return {d.scene_id: d for d in batch.directions}
        except Exception as e:
            print(f"-> {model_name} dilewati ({e})")
    raise RuntimeError("Agen Visual gagal membuat adegan.")


if __name__ == "__main__":
    load_keys()
    script_file = DATA_DIR / "2_script.json"
    if not script_file.exists():
        raise SystemExit("ERROR: Jalankan dulu agent/2_naskah.py!")

    data = json.loads(script_file.read_text(encoding="utf-8"))
    dirs = direct_visuals(data["scenes"])

    for s in data["scenes"]:
        d = dirs.get(s["id"])
        if d:
            s["svg_scene"] = clean_full_svg(d.svg_scene)
            s["camera"] = d.camera.model_dump()
            if d.pulses:
                s["pulses"] = [p.model_dump() for p in d.pulses]
            if d.callouts:
                s["callouts"] = [c.model_dump() for c in d.callouts]
            if d.actor_move:
                s["actor_move"] = d.actor_move.model_dump()
            if d.timeline_nodes:
                s["timeline_nodes"] = [n.model_dump() for n in d.timeline_nodes]

    out_file = DATA_DIR / "3_visual.json"
    out_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Selesai! Storyboard full-canvas tersimpan di: {out_file}")