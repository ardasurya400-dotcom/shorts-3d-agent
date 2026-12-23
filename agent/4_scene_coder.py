import argparse
import json
import os
import re
import subprocess
import time
from typing import List, Literal, Optional
from google.genai import types
from groq import Groq
from pydantic import BaseModel, Field
from config import DATA_DIR, VIDEO_STUDIO_DIR, get_gemini_client, load_keys

SCENES_TSX = VIDEO_STUDIO_DIR / "src" / "Scenes.tsx"
ROOT_TSX = VIDEO_STUDIO_DIR / "src" / "Root.tsx"
TIMING_JSON = VIDEO_STUDIO_DIR / "src" / "timing.json"


class BubbleSpec(BaseModel):
    text: str = Field(description="Teks singkat gelembung keterangan, maks 3 kata (TANPA emoji)")
    theme: Literal["cream", "blue", "orange"]
    tx: int = Field(description="Koordinat X ujung garis menunjuk objek/karakter (240-840)")
    ty: int = Field(description="Koordinat Y ujung garis menunjuk objek/karakter (450-1080)")
    bx: int = Field(description="Koordinat X posisi gelembung keterangan (260-820)")
    by: int = Field(description="Koordinat Y posisi gelembung keterangan (320-1150)")
    word_idx: int = Field(description="Urutan kata pemicu munculnya gelembung (0..6)")


class SceneDirectorSpec(BaseModel):
    scene_idx: int
    mood: Literal["happy", "explain", "shock", "think", "proud"]
    pose: Literal["wave", "explain", "point_up", "think", "shock", "proud"]
    enter_from: Literal["left", "right", "bottom"]
    char_x: int = Field(description="Posisi X karakter: 340 (kiri), 540 (tengah), atau 740 (kanan)")
    show_character: bool
    cam_motion: Literal["pan_right", "pan_left", "zoom_in", "zoom_out"]
    bubbles: List[BubbleSpec] = Field(description="1-2 gelembung keterangan menunjuk ke objek/karakter di adegan ini")
    thought_text: Optional[str] = Field(description="Teks pendek gelembung pikiran '...' jika karakter sedang mikir/bertanya, atau null")
    stat_number: int = Field(description="Angka StatPop jika adegan menyebut angka penting, 0 jika tidak")
    stat_label: str = Field(description="Label singkat StatPop jika stat_number > 0")


class AnimeDirectorPlan(BaseModel):
    scenes: List[SceneDirectorSpec]


def plan_anime_motion(groups: List[dict], script: dict) -> AnimeDirectorPlan:
    prompt = f"""
    Kamu adalah sutradara animasi anime explainer bergaya STORY Q (seperti video 'Charger Tanpa HP').
    Untuk tiap adegan (0..{len(groups)-1}), tentukan gerakan karakter anime, kamera latar, DAN gelembung keterangan (bubbles) yang menunjuk ke bagian layar dengan rapi!
    Daftar adegan: {json.dumps(groups, ensure_ascii=False)}
    Naskah: {json.dumps([{"group": s["scene_group"], "text": s["text"]} for s in script["sentences"]], ensure_ascii=False)}

    Aturan Posisi Penting:
    - Karakter berdiri di (char_x, y=1235), kepala karakter sekitar (char_x, y=930).
    - Taruh gelembung keterangan (bx, by) di area kosong (misal y=380..760 atau sisi berlawanan dari char_x), dengan ujung panahnya (tx, ty) menunjuk ke wajah/tangan karakter atau area latar (y=500..1020).
    - JANGAN menaruh gelembung di area paling atas (y < 240) atau area subtitle bawah (y > 1280).
    - DILARANG pakai emoji.
    """
    client = get_gemini_client("KEY_AGEN_VISUAL")
    for m in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen"]:
        try:
            print(f"-> Sutradara Anime menyusun gerakan + gelembung keterangan ({m})...")
            resp = client.models.generate_content(
                model=m,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=AnimeDirectorPlan),
            )
            return AnimeDirectorPlan.model_validate_json(resp.text)
        except Exception as e:
            print(f"-> {m} dilewati ({e})")
            time.sleep(2)

    if os.environ.get("GROQ_API_KEY"):
        gc = Groq(api_key=os.environ["GROQ_API_KEY"])
        hint = '\nBalas HANYA JSON: {"scenes":[{"scene_idx":0,"mood":"happy","pose":"explain","enter_from":"left","char_x":540,"show_character":true,"cam_motion":"pan_right","bubbles":[{"text":"Fakta Utama","theme":"cream","tx":540,"ty":880,"bx":320,"by":540,"word_idx":1}],"thought_text":null,"stat_number":0,"stat_label":""}]}'
        r = gc.chat.completions.create(model="openai/gpt-oss-120b", messages=[{"role": "user", "content": prompt + hint}])
        raw = re.sub(r"^```(?:json)?|```$", "", (r.choices[0].message.content or "").strip(), flags=re.MULTILINE).strip()
        return AnimeDirectorPlan.model_validate_json(raw)
    raise RuntimeError("Gagal merencanakan gerakan.")


def build_anime_project(groups: List[dict], plan: AnimeDirectorPlan, timing: dict):
    spec_map = {s.scene_idx: s for s in plan.scenes}
    scene_exports = []
    defs_lines = []
    pop_cues = []

    for idx, g in enumerate(groups):
        sp = spec_map.get(idx)
        mood = sp.mood if sp else "explain"
        pose = sp.pose if sp else "explain"
        enter_from = sp.enter_from if sp else "bottom"
        char_x = sp.char_x if sp else 540
        show_char = sp.show_character if sp else True
        cam = sp.cam_motion if sp else "pan_right"

        si = min(g["first_si"], len(timing["sentences"]) - 1)
        from_sec = 0.0 if idx == 0 else timing["sentences"][si]["start"]
        words_len = max(1, len(timing["sentences"][si]["words"]))

        parts_jsx = []
        if show_char:
            parts_jsx.append(
                f'<AnimeActor x={{{char_x}}} y={{1235}} scale={{1.75}} mood="{mood}" pose="{pose}" enterFrom="{enter_from}" glasses={{true}} />'
            )

        if sp and sp.thought_text and show_char:
            th_x = min(840, char_x + 170) if char_x < 650 else max(240, char_x - 170)
            tt = sp.thought_text.replace('"', "'")[:16]
            parts_jsx.append(f'<ThoughtBubble text="{tt}" x={{{th_x}}} y={{660}} at={{cue({si}, 0) + 0.35}} />')

        if sp and sp.stat_number > 0:
            sl = sp.stat_label.replace('"', "'")[:22]
            sx = 540 if not show_char else (750 if char_x < 500 else 330)
            parts_jsx.append(f'<StatPop target={{{sp.stat_number}}} label="{sl}" x={{{sx}}} y={{470}} at={{cue({si}, 0) + 0.2}} />')

        if sp:
            for b in sp.bubbles[:2]:
                wi = max(0, min(b.word_idx, words_len - 1))
                bt = b.text.replace('"', "'")[:22]
                parts_jsx.append(
                    f'<CalloutBubble text="{bt}" tx={{{b.tx}}} ty={{{b.ty}}} bx={{{b.bx}}} by={{{b.by}}} at={{cue({si}, {wi})}} theme="{b.theme}" />'
                )
                pop_cues.append(f"  {{t: cu({si}, {wi}), n: 'pop', v: 0.42}},")

        body = "\n      ".join(parts_jsx) if parts_jsx else "<g />"
        scene_exports.append(f"export const Scene{idx} = () => (\n  <>\n      {body}\n  </>\n);")

        pill_txt = g["pill_label"].replace('"', "'")[:20]
        defs_lines.append(
            f"  {{from: {from_sec}, bg: '{g['bg_rel']}', cam: '{cam}', fx: '{g['anime_fx']}', pill: '{pill_txt}', C: S.Scene{idx}}},"
        )

    scenes_code = (
        "import {cue} from './lib';\n"
        "import {AnimeActor} from './AnimeActor';\n"
        "import {CalloutBubble, StatPop, ThoughtBubble} from './MotionHud';\n\n"
        + "\n\n".join(scene_exports)
        + "\n"
    )
    SCENES_TSX.write_text(scenes_code, encoding="utf-8")

    root_code = f"""import React from 'react';
import {{AbsoluteFill, Audio, Composition, Img, Sequence, interpolate, staticFile, useCurrentFrame, continueRender, delayRender}} from 'remotion';
import {{SceneStartProvider, FONT, prog}} from './lib';
import * as S from './Scenes';
import {{AnimeParticles, AnimeSpeedLines}} from './AnimeFx';
import {{Subtitles}} from './Subtitles';
import {{Logo}} from './Logo';
import timing from './timing.json';

const FPS = 30;
export const TOTAL = Math.max(90, Math.ceil((timing.duration + 0.5) * FPS));

type CamMotion = 'pan_right' | 'pan_left' | 'zoom_in' | 'zoom_out';
type AnimeFxType = 'none' | 'speed_lines' | 'sakura' | 'spark';
type SceneDef = {{from: number; bg: string; cam: CamMotion; fx: AnimeFxType; pill: string; C: React.FC}};

const scenes: SceneDef[] = [
{chr(10).join(defs_lines)}
];

const SceneWrap: React.FC<{{def: SceneDef; idx: number; dur: number}}> = ({{def, idx, dur}}) => {{
  const f = useCurrentFrame();
  const t = f / FPS;
  const p = prog(t, 0, 0.35);
  const clip = idx % 2 === 0 ? `inset(0 ${{(1 - p) * 100}}% 0 0)` : `inset(0 0 0 ${{(1 - p) * 100}}%)`;
  const pr = Math.min(f / Math.max(1, dur), 1);

  let bgScale = 1.1;
  let bgX = 0;
  if (def.cam === 'pan_right') {{
    bgScale = 1.15;
    bgX = interpolate(pr, [0, 1], [-45, 45]);
  }} else if (def.cam === 'pan_left') {{
    bgScale = 1.15;
    bgX = interpolate(pr, [0, 1], [45, -45]);
  }} else if (def.cam === 'zoom_in') {{
    bgScale = interpolate(pr, [0, 1], [1.04, 1.18]);
  }} else {{
    bgScale = interpolate(pr, [0, 1], [1.2, 1.05]);
  }}

  const Scene = def.C;
  return (
    <AbsoluteFill style={{{{clipPath: idx === 0 ? undefined : clip, backgroundColor: '#0b1120', overflow: 'hidden'}}}}>
      <Img
        src={{staticFile(def.bg)}}
        style={{{{
          position: 'absolute',
          inset: 0,
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: `translateX(${{bgX}}px) scale(${{bgScale}})`,
        }}}}
      />
      <div
        style={{{{
          position: 'absolute',
          inset: 0,
          background: 'linear-gradient(180deg, rgba(10,14,26,0.58) 0%, transparent 25%, transparent 72%, rgba(10,14,26,0.75) 100%)',
        }}}}
      />
      <AnimeSpeedLines active={{def.fx === 'speed_lines'}} />
      <AnimeParticles mode={{def.fx === 'sakura' ? 'sakura' : 'spark'}} />

      <svg viewBox="0 0 1080 1920" width="100%" height="100%" style={{{{position: 'absolute', inset: 0}}}}>
        <Scene />
      </svg>

      {{/* Kapsul Bab Kiri Atas (gaya CHARGER TANPA HP) */}}
      <div
        style={{{{
          position: 'absolute',
          top: 66,
          left: 44,
          display: 'inline-flex',
          alignItems: 'center',
          gap: 12,
          backgroundColor: 'rgba(15, 23, 42, 0.9)',
          border: '2.5px solid #FACC15',
          borderRadius: 999,
          padding: '10px 24px',
          boxShadow: '0 8px 20px rgba(0,0,0,0.4)',
          fontFamily: FONT,
        }}}}
      >
        <div style={{{{width: 12, height: 12, borderRadius: '50%', backgroundColor: '#FACC15', boxShadow: '0 0 8px #FACC15'}}}} />
        <span style={{{{color: '#F8FAFC', fontSize: 26, fontWeight: 700, letterSpacing: 0.5}}}}>{{def.pill}}</span>
      </div>
    </AbsoluteFill>
  );
}};

const cu = (si: number, wi: number) => timing.sentences[si]?.words[wi]?.s ?? 0;
const sfx: {{t: number; n: string; v: number}}[] = [
  ...scenes.slice(1).map((s) => ({{t: s.from, n: s.fx === 'speed_lines' ? 'ding' : 'whoosh', v: 0.28}})),
{chr(10).join(pop_cues)}
];

const Video: React.FC = () => (
  <AbsoluteFill style={{{{background: '#0b1120'}}}}>
    {{scenes.map((s, i) => {{
      const from = Math.round(s.from * FPS);
      const next = i + 1 < scenes.length ? Math.round(scenes[i + 1].from * FPS) + 12 : TOTAL;
      const dur = Math.max(15, next - from);
      return (
        <Sequence key={{i}} from={{from}} durationInFrames={{Math.min(dur, TOTAL - from)}}>
          <SceneStartProvider value={{from / FPS}}>
            <SceneWrap def={{s}} idx={{i}} dur={{dur}} />
          </SceneStartProvider>
        </Sequence>
      );
    }})}}
    <Subtitles />
    <Logo />
    <Audio src={{staticFile('vo.wav')}} volume={{1}} />
    <Audio src={{staticFile('music.wav')}} volume={{0.12}} loop />
    {{sfx.map((x, i) => (
      <Sequence key={{i}} from={{Math.round(x.t * FPS)}} durationInFrames={{35}}>
        <Audio src={{staticFile(`sfx/${{x.n}}.wav`)}} volume={{x.v * 0.6}} />
      </Sequence>
    ))}}
  </AbsoluteFill>
);

export const RemotionRoot: React.FC = () => {{
  const [h] = React.useState(() => delayRender('font'));
  React.useEffect(() => {{
    const ff = new FontFace('Poppins', 'url(' + staticFile('fonts/Poppins-Bold.ttf') + ')', {{weight: '700'}});
    ff.load().then((f) => {{
      document.fonts.add(f);
      continueRender(h);
    }}).catch(() => continueRender(h));
  }}, [h]);
  return <Composition id="StoryQ" component={{Video}} durationInFrames={{TOTAL}} fps={{FPS}} width={{1080}} height={{1920}} />;
}};
"""
    ROOT_TSX.write_text(root_code, encoding="utf-8")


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
    script = json.loads((DATA_DIR / "2_script.json").read_text(encoding="utf-8"))
    timing = json.loads(TIMING_JSON.read_text(encoding="utf-8"))

    groups_map = {}
    for si, s in enumerate(script["sentences"]):
        gid = s.get("scene_group", si)
        if gid not in groups_map:
            groups_map[gid] = {
                "gid": gid,
                "first_si": si,
                "anime_fx": s.get("anime_fx", "spark"),
                "pill_label": s.get("pill_label") or script["title"][:18],
                "summary_text": s["text"],
            }

    groups = [groups_map[k] for k in sorted(groups_map.keys())]
    for idx, g in enumerate(groups):
        g["bg_rel"] = f"assets/bg_{idx}.png"

    plan = plan_anime_motion(groups, script)
    build_anime_project(groups, plan, timing)

    res = subprocess.run(["npx", "tsc", "--noEmit"], cwd=str(VIDEO_STUDIO_DIR), capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"TypeScript Error:\n{res.stdout}\n{res.stderr}")

    print("-> Anime Bergerak + Gelembung Keterangan siap!")
    save_history(script["title"])

    if args.render:
        subprocess.run(
            ["npx", "remotion", "render", "StoryQ", "out/anime_storyq.mp4", "--concurrency=1"],
            cwd=str(VIDEO_STUDIO_DIR),
            check=True,
        )
        print("SELESAI! Video tersimpan di: video-studio/out/anime_storyq.mp4")