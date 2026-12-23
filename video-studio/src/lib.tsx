import React, {createContext, useContext} from 'react';
import {Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import timing from './timing.json';

export const C = {
  cream: '#FFF6E5',
  blue: '#BFE0F5',
  blueSoft: '#DCEFFA',
  teal: '#69D1CE',
  tealSoft: '#D3F2EE',
  yellow: '#FFE49A',
  yellowSoft: '#FFF1C9',
  orange: '#FFC49B',
  peachSoft: '#FFE6D3',
  coral: '#FF9F9A',
  coralSoft: '#FFD9D4',
  lav: '#D9CCF5',
  lavSoft: '#E8E0F8',
  ink: '#2B2D3A',
  white: '#FFFFFF',
  water: '#A9D8F2',
  green: '#7ED6A8',
};

export const ink = {
  stroke: C.ink,
  strokeWidth: 7,
  strokeLinejoin: 'round' as const,
  strokeLinecap: 'round' as const,
};
export const FONT = 'Poppins, "Inter", sans-serif';

const SceneStart = createContext(0);
export const SceneStartProvider = SceneStart.Provider;

export function useA() {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return f / fps + useContext(SceneStart);
}

export const cue = (si: number, wi: number) => {
  const sent = timing.sentences[si];
  if (!sent || !sent.words.length) return 0;
  return sent.words[Math.min(wi, sent.words.length - 1)].s;
};
export const cueEnd = (si: number, wi: number) => {
  const sent = timing.sentences[si];
  if (!sent || !sent.words.length) return 0;
  return sent.words[Math.min(wi, sent.words.length - 1)].e;
};

export const ease = Easing.bezier(0.22, 1, 0.36, 1);
export const prog = (t: number, a: number, b: number) =>
  interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
export const lin = (t: number, a: number, b: number) =>
  interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
export function usePop(at: number, damping = 11, stiffness = 170) {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const start = useContext(SceneStart);
  return spring({frame: f - (at - start) * fps, fps, config: {damping, stiffness, mass: 0.8}});
}
export const mix = (a: number, b: number, p: number) => a + (b - a) * p;

// ───────── Komponen Inti STORY Q ─────────
export const Pill: React.FC<{
  text: string; x: number; y: number; fill?: string; color?: string; fs?: number; at: number; rot?: number;
}> = ({text, x, y, fill = C.coral, color = C.ink, fs = 72, at, rot = 0}) => {
  const p = usePop(at);
  const w = text.length * fs * 0.68 + 115;
  const h = fs * 1.45;
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${Math.max(p, 0)})`} opacity={Math.min(p * 3, 1)}>
      <rect x={-w / 2 + 8} y={-h / 2 + 10} width={w} height={h} rx={h / 2} fill={C.ink} opacity={0.18} />
      <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={h / 2} fill={fill} {...ink} />
      <text x={0} y={fs * 0.35} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={fs} fill={color}>
        {text}
      </text>
    </g>
  );
};

export const Label: React.FC<{text: string; x: number; y: number; fs?: number; at: number; fill?: string}> = ({
  text, x, y, fs = 38, at, fill = C.ink,
}) => {
  const p = prog(useA(), at, at + 0.35);
  return (
    <text x={x} y={y + (1 - p) * 20} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={fs} fill={fill} opacity={p}>
      {text}
    </text>
  );
};

export const CrossMark: React.FC<{x: number; y: number; s?: number; at: number; color?: string}> = ({
  x, y, s = 1, at, color = C.coral,
}) => {
  const p = usePop(at, 9, 190);
  return (
    <g transform={`translate(${x} ${y}) scale(${Math.max(p, 0) * s}) rotate(${(1 - Math.min(p, 1)) * -40})`}>
      <circle r={70} fill={color} {...ink} />
      <path d="M-30,-30 L30,30 M30,-30 L-30,30" stroke={C.white} strokeWidth={16} strokeLinecap="round" />
    </g>
  );
};

export const CheckMark: React.FC<{x: number; y: number; s?: number; at: number; color?: string}> = ({
  x, y, s = 1, at, color = C.green,
}) => {
  const p = usePop(at, 9, 190);
  return (
    <g transform={`translate(${x} ${y}) scale(${Math.max(p, 0) * s})`}>
      <circle r={70} fill={color} {...ink} />
      <path d="M-32,2 L-8,28 L34,-24" stroke={C.white} strokeWidth={17} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </g>
  );
};

export const CardBox: React.FC<{x: number; y: number; w?: number; h?: number; fill?: string; at?: number; children?: React.ReactNode}> = ({
  x, y, w = 420, h = 500, fill = C.white, at = 0, children,
}) => {
  const p = usePop(at);
  return (
    <g transform={`translate(${x} ${y}) scale(${Math.max(p, 0)})`} opacity={Math.min(p * 2, 1)}>
      <rect x={-w / 2 + 10} y={-h / 2 + 12} width={w} height={h} rx={44} fill={C.ink} opacity={0.14} />
      <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={44} fill={fill} {...ink} />
      {children}
    </g>
  );
};

export const Arrow: React.FC<{x1: number; y1: number; x2: number; y2: number; at: number; color?: string}> = ({
  x1, y1, x2, y2, at, color = C.ink,
}) => {
  const p = prog(useA(), at, at + 0.45);
  const cx = mix(x1, x2, p);
  const cy = mix(y1, y2, p);
  const ang = Math.atan2(y2 - y1, x2 - x1);
  const a1 = ang + 2.5;
  const a2 = ang - 2.5;
  return (
    <g opacity={p > 0.02 ? 1 : 0}>
      <line x1={x1} y1={y1} x2={cx} y2={cy} stroke={color} strokeWidth={9} strokeLinecap="round" />
      {p > 0.5 && (
        <path
          d={`M${cx + Math.cos(a1) * 26},${cy + Math.sin(a1) * 26} L${cx},${cy} L${cx + Math.cos(a2) * 26},${cy + Math.sin(a2) * 26}`}
          fill="none" stroke={color} strokeWidth={9} strokeLinecap="round" strokeLinejoin="round"
        />
      )}
    </g>
  );
};

// ───────── Properti & Karakter Serbaguna ─────────
export const Person: React.FC<{x: number; y: number; s?: number; fill?: string; mood?: 'happy' | 'shock' | 'think'; wave?: number}> = ({
  x, y, s = 1, fill = C.teal, mood = 'happy', wave = 0,
}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M-70,130 C-70,35 -45,10 0,10 C45,10 70,35 70,130 Z" fill={fill} {...ink} />
    <path d={`M-65,65 L${-105},${95 - Math.sin(wave) * 24}`} stroke={C.ink} strokeWidth={12} strokeLinecap="round" />
    <path d={`M65,65 L${105},${45 + Math.cos(wave) * 28}`} stroke={C.ink} strokeWidth={12} strokeLinecap="round" />
    <circle cx={0} cy={-45} r={54} fill={C.peachSoft} {...ink} />
    <circle cx={-18} cy={-52} r={6} fill={C.ink} />
    <circle cx={18} cy={-52} r={6} fill={C.ink} />
    {mood === 'happy' && <path d="M-18,-30 Q0,-12 18,-30" fill="none" stroke={C.ink} strokeWidth={6} strokeLinecap="round" />}
    {mood === 'shock' && <ellipse cx={0} cy={-26} rx={12} ry={16} fill={C.coral} stroke={C.ink} strokeWidth={5} />}
    {mood === 'think' && <line x1={-12} y1={-26} x2={14} y2={-30} stroke={C.ink} strokeWidth={6} strokeLinecap="round" />}
  </g>
);

export const Brain: React.FC<{x: number; y: number; s?: number; pulse?: number}> = ({x, y, s = 1, pulse = 0}) => (
  <g transform={`translate(${x} ${y}) scale(${s * (1 + Math.sin(pulse * 5) * 0.03)})`}>
    <path d="M-110,15 C-145,-20 -125,-95 -60,-100 C-30,-125 35,-125 65,-100 C130,-95 145,-15 105,25 C120,65 80,105 30,90 C10,115 -40,110 -55,85 C-105,95 -135,55 -110,15 Z" fill={C.coralSoft} {...ink} />
    <path d="M-40,-70 Q-20,-35 -55,-10 M20,-75 Q50,-40 15,-5 M-20,30 Q10,10 45,35 M0,-100 L0,85" fill="none" stroke={C.ink} strokeWidth={6} strokeLinecap="round" />
  </g>
);

export const Bulb: React.FC<{x: number; y: number; s?: number}> = ({x, y, s = 1}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M0,-90 C60,-90 86,-40 70,10 C62,36 40,48 40,72 L-40,72 C-40,48 -62,36 -70,10 C-86,-40 -60,-90 0,-90 Z" fill={C.yellow} {...ink} />
    <rect x={-40} y={72} width={80} height={22} rx={8} fill={C.lav} {...ink} />
    <rect x={-30} y={94} width={60} height={20} rx={8} fill={C.lav} {...ink} />
    <path d="M-24,-40 C-30,-20 -22,0 -8,8" fill="none" stroke={C.white} strokeWidth={8} strokeLinecap="round" />
  </g>
);

export const Gear: React.FC<{x: number; y: number; s?: number; rot?: number; fill?: string}> = ({x, y, s = 1, rot = 0, fill = C.yellow}) => {
  let d = '';
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    const w = Math.PI / 16;
    [[a - w * 1.1, 70], [a - w * 0.7, 98], [a + w * 0.7, 98], [a + w * 1.1, 70]].forEach(([ang, r], k) => {
      d += `${i === 0 && k === 0 ? 'M' : 'L'}${Math.cos(ang) * r},${Math.sin(ang) * r} `;
    });
  }
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
      <path d={`${d}Z`} fill={fill} {...ink} />
      <circle r={34} fill={C.cream} {...ink} />
    </g>
  );
};

export const Calendar: React.FC<{x: number; y: number; s?: number; crossed?: number}> = ({x, y, s = 1, crossed = 0}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <rect x={-112} y={-110} width={224} height={240} rx={26} fill={C.white} {...ink} />
    <path d="M-112,-60 L-112,-84 Q-112,-110 -86,-110 L86,-110 Q112,-110 112,-84 L112,-60 Z" fill={C.coral} {...ink} />
    <rect x={-62} y={-128} width={22} height={44} rx={11} fill={C.ink} />
    <rect x={40} y={-128} width={22} height={44} rx={11} fill={C.ink} />
    {Array.from({length: 12}).map((_, i) => {
      const cx = -66 + (i % 4) * 44;
      const cy = -26 + Math.floor(i / 4) * 52;
      const done = i < crossed;
      return (
        <g key={i}>
          <rect x={cx - 17} y={cy - 17} width={34} height={34} rx={9} fill={done ? C.yellow : C.cream} stroke={C.ink} strokeWidth={4} />
          {done && <path d={`M${cx - 9},${cy - 9} L${cx + 9},${cy + 9} M${cx + 9},${cy - 9} L${cx - 9},${cy + 9}`} stroke={C.ink} strokeWidth={5} strokeLinecap="round" />}
        </g>
      );
    })}
  </g>
);

export const Rocket: React.FC<{x: number; y: number; s?: number; rot?: number; t?: number}> = ({x, y, s = 1, rot = 0, t = 0}) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <path d={`M-25,75 Q0,${125 + Math.sin(t * 20) * 16} 25,75 Z`} fill={C.orange} {...ink} />
    <path d="M-38,25 L-70,70 L-32,65 Z M38,25 L70,70 L32,65 Z" fill={C.coral} {...ink} />
    <path d="M0,-120 C45,-70 48,15 36,70 L-36,70 C-48,15 -45,-70 0,-120 Z" fill={C.white} {...ink} />
    <circle cx={0} cy={-25} r={22} fill={C.blue} {...ink} />
  </g>
);

export const Globe: React.FC<{x: number; y: number; s?: number; rot?: number}> = ({x, y, s = 1, rot = 0}) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <circle r={100} fill={C.blue} {...ink} />
    <path d="M-65,-40 Q-20,-60 -10,-15 Q10,15 -35,55 Q-70,35 -65,-40 Z M25,-60 Q75,-35 65,25 Q35,55 15,10 Z" fill={C.green} {...ink} strokeWidth={5} />
  </g>
);

export const Clock: React.FC<{x: number; y: number; s?: number; t?: number}> = ({x, y, s = 1, t = 0}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <circle r={95} fill={C.white} {...ink} />
    <circle r={8} fill={C.ink} />
    <line x1={0} y1={0} x2={Math.cos(t * 1.2) * 45} y2={Math.sin(t * 1.2) * 45} stroke={C.ink} strokeWidth={8} strokeLinecap="round" />
    <line x1={0} y1={0} x2={Math.cos(t * 5) * 68} y2={Math.sin(t * 5) * 68} stroke={C.coral} strokeWidth={6} strokeLinecap="round" />
  </g>
);

export const Coin: React.FC<{x: number; y: number; s?: number}> = ({x, y, s = 1}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <circle r={72} fill={C.yellow} {...ink} />
    <circle r={52} fill={C.yellowSoft} stroke={C.ink} strokeWidth={4} />
    <text y={22} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={62} fill={C.ink}>$</text>
  </g>
);

export const Book: React.FC<{x: number; y: number; s?: number; fill?: string}> = ({x, y, s = 1, fill = C.teal}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <rect x={-85} y={-65} width={170} height={130} rx={18} fill={fill} {...ink} />
    <rect x={-62} y={-42} width={124} height={84} rx={8} fill={C.white} {...ink} strokeWidth={5} />
    <line x1={-40} y1={-15} x2={40} y2={-15} stroke={C.ink} strokeWidth={5} strokeLinecap="round" />
    <line x1={-40} y1={12} x2={20} y2={12} stroke={C.ink} strokeWidth={5} strokeLinecap="round" />
  </g>
);

export const Magnifier: React.FC<{x: number; y: number; s?: number; rot?: number}> = ({x, y, s = 1, rot = -30}) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`}>
    <rect x={-14} y={62} width={28} height={90} rx={14} fill={C.orange} {...ink} />
    <circle r={68} fill={C.blueSoft} opacity={0.85} {...ink} />
    <path d="M-36,-24 C-24,-40 0,-46 18,-38" fill="none" stroke={C.white} strokeWidth={8} strokeLinecap="round" />
  </g>
);

export const Battery: React.FC<{x: number; y: number; s?: number; level?: number}> = ({x, y, s = 1, level = 0.7}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <rect x={-26} y={-118} width={52} height={20} rx={8} fill={C.ink} />
    <rect x={-62} y={-100} width={124} height={200} rx={24} fill={C.white} {...ink} />
    <rect x={-44} y={84 - level * 168} width={88} height={Math.max(8, level * 168)} rx={12} fill={level > 0.35 ? C.green : C.coral} />
  </g>
);

export const Atom: React.FC<{x: number; y: number; s?: number; t?: number}> = ({x, y, s = 1, t = 0}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    {[0, 60, 120].map((a) => (
      <ellipse key={a} rx={110} ry={40} fill="none" stroke={C.ink} strokeWidth={6} transform={`rotate(${a + t * 25})`} />
    ))}
    <circle r={24} fill={C.coral} {...ink} />
  </g>
);

export const Deco: React.FC<{base: string; dark?: string}> = ({base, dark = 'rgba(255,255,255,0.45)'}) => {
  const t = useA();
  return (
    <>
      <rect width={1080} height={1920} fill={base} />
      <circle cx={140 + Math.sin(t * 0.5) * 30} cy={420 + Math.cos(t * 0.4) * 24} r={210} fill={dark} />
      <circle cx={960 + Math.cos(t * 0.45) * 26} cy={1080 + Math.sin(t * 0.5) * 30} r={260} fill={dark} />
      <circle cx={820 + Math.sin(t * 0.6) * 20} cy={250} r={90} fill={dark} />
      <rect x={-60 + Math.sin(t * 0.35) * 24} y={1180} width={280} height={280} rx={70} fill={dark} transform={`rotate(${16 + t * 3} 80 1320)`} />
      {Array.from({length: 14}).map((_, i) => (
        <circle key={i} cx={80 + (i % 7) * 150} cy={230 + Math.floor(i / 7) * 1060 + Math.sin(t + i) * 6} r={6} fill={C.ink} opacity={0.08} />
      ))}
    </>
  );
};