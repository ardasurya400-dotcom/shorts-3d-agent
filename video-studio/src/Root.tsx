import React from 'react';
import {AbsoluteFill, Audio, Composition, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame, continueRender, delayRender} from 'remotion';
import {SceneStartProvider, prog, ease} from './lib';
import {interpolate} from 'remotion';
import * as S from './Scenes';
import {Scene3D} from './Scene3D';
import {Subtitles} from './Subtitles';
import {Logo} from './Logo';
import timing from './timing.json';

const FPS = 30;
export const TOTAL = Math.max(90, Math.ceil((timing.duration + 0.5) * FPS));

type CamMotion = 'snap_zoom_in' | 'pan_right' | 'pan_left' | 'zoom_out' | 'pulse_zoom';
type SceneDef = {from: number; img: string; isVideo?: boolean; cam: CamMotion; C: React.FC};
const scenes: SceneDef[] = [
  {from: 0.0, img: 'assets/scene_0.png', isVideo: false, cam: 'pan_right', C: S.Scene0},
  {from: 10.02, img: 'assets/scene_1.png', isVideo: false, cam: 'snap_zoom_in', C: S.Scene1},
  {from: 22.0, img: 'assets/scene_2.png', isVideo: false, cam: 'zoom_out', C: S.Scene2},
  {from: 30.78, img: 'assets/scene_3.png', isVideo: false, cam: 'pulse_zoom', C: S.Scene3},
  {from: 40.22, img: 'assets/scene_4.png', isVideo: false, cam: 'pan_left', C: S.Scene4},
  {from: 51.12, img: 'assets/scene_5.png', isVideo: false, cam: 'snap_zoom_in', C: S.Scene5},
];

const SceneWrap: React.FC<{def: SceneDef; idx: number; dur: number}> = ({def, idx, dur}) => {
  const f = useCurrentFrame();
  const p = prog(f / FPS, 0, 0.4);
  const clip = idx % 2 === 0 ? `inset(0 ${(1 - p) * 100}% 0 0)` : `inset(0 0 0 ${(1 - p) * 100}%)`;
  const pr = Math.min(f / Math.max(1, dur), 1);

  let scale = 1.08;
  let tx = 0;
  let rotY = 0;
  if (def.cam === 'snap_zoom_in') {
    scale = interpolate(pr, [0, 0.14, 1], [1.26, 1.05, 1.15], {easing: ease});
    rotY = -2.5 + 5 * pr;
  } else if (def.cam === 'pan_right') {
    scale = 1.16;
    tx = interpolate(pr, [0, 1], [-45, 45]);
  } else if (def.cam === 'pan_left') {
    scale = 1.16;
    tx = interpolate(pr, [0, 1], [45, -45]);
  } else if (def.cam === 'zoom_out') {
    scale = interpolate(pr, [0, 1], [1.26, 1.04]);
  } else {
    scale = 1.06 + Math.abs(Math.sin(pr * Math.PI * 2)) * 0.06;
  }

  const mediaStyle: React.CSSProperties = {
    position: 'absolute',
    inset: 0,
    width: '100%',
    height: '100%',
    objectFit: 'cover',
    transform: `perspective(1200px) rotateY(${rotY}deg) translateX(${tx}px) scale(${scale})`,
  };

  const Scene = def.C;
  return (
    <AbsoluteFill style={{clipPath: idx === 0 ? undefined : clip, backgroundColor: '#0b1120', overflow: 'hidden'}}>
      {def.isVideo ? (
        <OffthreadVideo src={staticFile(def.img)} muted style={mediaStyle} />
      ) : (
        <Img src={staticFile(def.img)} style={mediaStyle} />
      )}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background: 'linear-gradient(180deg, rgba(8,12,24,0.68) 0%, rgba(8,12,24,0.08) 32%, rgba(8,12,24,0.12) 68%, rgba(8,12,24,0.86) 100%)',
        }}
      />
      <svg viewBox="0 0 1080 1920" width="100%" height="100%" style={{position: 'absolute', inset: 0}}>
        <Scene />
      </svg>
    </AbsoluteFill>
  );
};

const cu = (si: number, wi: number) => timing.sentences[si]?.words[wi]?.s ?? 0;
const sfx: {t: number; n: string; v: number}[] = [
  ...scenes.slice(1).map((s) => ({t: s.from, n: 'whoosh', v: 0.24})),
  {t: cu(0, 2), n: 'pop', v: 0.45},
  {t: cu(1, 9), n: 'sparkle', v: 0.5},
  {t: cu(2, 1), n: 'ding', v: 0.45},
  {t: cu(3, 4), n: 'boop', v: 0.4},
  {t: cu(5, 10), n: 'sparkle', v: 0.5},
  {t: cu(6, 0), n: 'ding', v: 0.45},
  {t: cu(8, 6), n: 'tick', v: 0.4},
  {t: cu(10, 5), n: 'sparkle', v: 0.5},
];

const Video: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  let activeIdx = 0;
  for (let i = 0; i < scenes.length; i++) {
    if (t >= scenes[i].from) activeIdx = i;
  }
  const fromF = Math.round(scenes[activeIdx].from * FPS);
  const nextF = activeIdx + 1 < scenes.length ? Math.round(scenes[activeIdx + 1].from * FPS) : TOTAL;

  return (
    <AbsoluteFill style={{background: '#0b1120'}}>
      {scenes.map((s, i) => {
        const from = Math.round(s.from * FPS);
        const next = i + 1 < scenes.length ? Math.round(scenes[i + 1].from * FPS) + 14 : TOTAL;
        const dur = Math.max(15, next - from);
        return (
          <Sequence key={i} from={from} durationInFrames={Math.min(dur, TOTAL - from)}>
            <SceneStartProvider value={from / FPS}>
              <SceneWrap def={s} idx={i} dur={dur} />
            </SceneStartProvider>
          </Sequence>
        );
      })}
      <Subtitles />
      <Logo />
      <Audio src={staticFile('vo.wav')} volume={1} />
      <Audio src={staticFile('music.wav')} volume={0.11} loop />
      {sfx.map((x, i) => (
        <Sequence key={i} from={Math.round(x.t * FPS)} durationInFrames={40}>
          <Audio src={staticFile(`sfx/${x.n}.wav`)} volume={x.v * 0.6} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

export const RemotionRoot: React.FC = () => {
  const [h] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    const ff = new FontFace('Poppins', 'url(' + staticFile('fonts/Poppins-Bold.ttf') + ')', {weight: '700'});
    ff.load().then((f) => {
      document.fonts.add(f);
      continueRender(h);
    }).catch(() => continueRender(h));
  }, [h]);
  return <Composition id="StoryQ" component={Video} durationInFrames={TOTAL} fps={FPS} width={1080} height={1920} />;
};
