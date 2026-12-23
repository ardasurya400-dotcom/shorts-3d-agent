import {interpolate} from 'remotion';
import {C, FONT, prog, useA, usePop} from './lib';

export type BubbleTheme = 'cream' | 'blue' | 'orange' | 'dark';

const BUBBLE_STYLES: Record<BubbleTheme, {bg: string; text: string; border: string}> = {
  cream: {bg: '#FEF3C7', text: '#1E293B', border: '#1E293B'},
  blue: {bg: '#0284C7', text: '#FFFFFF', border: '#38BDF8'},
  orange: {bg: '#EA580C', text: '#FFFFFF', border: '#FDBA74'},
  dark: {bg: 'rgba(15, 23, 42, 0.92)', text: '#F8FAFC', border: '#FACC15'},
};

// Gelembung Keterangan persis gaya video CHARGER TANPA HP (garis kuning + titik glow)
export const CalloutBubble: React.FC<{
  text: string;
  tx: number;
  ty: number;
  bx: number;
  by: number;
  at: number;
  theme?: BubbleTheme;
}> = ({text, tx, ty, bx, by, at, theme = 'cream'}) => {
  const p = prog(useA(), at, at + 0.32);
  const pop = usePop(at + 0.08, 12, 180);
  if (p <= 0.01) return null;

  const st = BUBBLE_STYLES[theme];
  const cx = bx + (tx - bx) * p;
  const cy = by + (ty - by) * p;
  const w = Math.max(210, text.length * 20 + 68);

  return (
    <g>
      {/* Garis penunjuk kuning dengan outline gelap */}
      <line x1={bx} y1={by} x2={cx} y2={cy} stroke="#0F172A" strokeWidth={9} strokeLinecap="round" />
      <line x1={bx} y1={by} x2={cx} y2={cy} stroke="#FACC15" strokeWidth={4.5} strokeLinecap="round" />

      {/* Titik target bercahaya */}
      {p > 0.75 && (
        <g transform={`translate(${tx} ${ty})`}>
          <circle r={18} fill="rgba(250, 204, 21, 0.35)" />
          <circle r={9} fill="#FACC15" stroke="#0F172A" strokeWidth={3} />
        </g>
      )}

      {/* Gelembung Keterangan */}
      <g transform={`translate(${bx} ${by}) scale(${Math.max(pop, 0)})`} opacity={Math.min(pop * 3, 1)}>
        <rect x={-w / 2 + 4} y={-34 + 6} width={w} height={68} rx={34} fill="rgba(0,0,0,0.35)" />
        <rect x={-w / 2} y={-34} width={w} height={68} rx={34} fill={st.bg} stroke={st.border} strokeWidth={4.5} />
        <text y={10} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={29} fill={st.text}>
          {text}
        </text>
      </g>
    </g>
  );
};

// Gelembung Pikiran (...) di dekat kepala karakter
export const ThoughtBubble: React.FC<{
  text?: string;
  x: number;
  y: number;
  at: number;
}> = ({text = '• • •', x, y, at}) => {
  const t = useA();
  const p = usePop(at, 11, 170);
  if (t < at) return null;
  const floatY = Math.sin(t * 3.5) * 6;
  const w = Math.max(150, text.length * 20 + 60);

  return (
    <g transform={`translate(${x} ${y + floatY}) scale(${Math.max(p, 0)})`} opacity={Math.min(p * 3, 1)}>
      <circle cx={-35} cy={78} r={10} fill="#FFFFFF" stroke="#0F172A" strokeWidth={4} />
      <circle cx={-18} cy={52} r={15} fill="#FFFFFF" stroke="#0F172A" strokeWidth={4} />
      <rect x={-w / 2} y={-36} width={w} height={72} rx={36} fill="#FFFFFF" stroke="#0F172A" strokeWidth={4.5} />
      <text y={10} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={28} fill="#0F172A">
        {text}
      </text>
    </g>
  );
};

export const StatPop: React.FC<{
  target: number;
  suffix?: string;
  label: string;
  x: number;
  y: number;
  at: number;
  color?: string;
}> = ({target, suffix = '', label, x, y, at, color = C.yellow}) => {
  const t = useA();
  const p = usePop(at, 12, 180);
  const countP = prog(t, at, at + 0.9);
  const val = Math.round(target * countP);
  const w = Math.max(280, label.length * 19 + 80);

  return (
    <g transform={`translate(${x} ${y}) scale(${Math.max(p, 0)})`} opacity={Math.min(p * 3, 1)}>
      <rect x={-w / 2} y={-95} width={w} height={190} rx={28} fill="rgba(11, 17, 32, 0.86)" stroke={color} strokeWidth={4} />
      <text y={8} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={84} fill={color}>
        {val.toLocaleString('id-ID')}{suffix}
      </text>
      <text y={58} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={28} fill={C.white}>
        {label}
      </text>
    </g>
  );
};

export const FactBadge: React.FC<{
  title: string;
  subtitle: string;
  x: number;
  y: number;
  at: number;
  fromLeft?: boolean;
  accent?: string;
}> = ({title, subtitle, x, y, at, fromLeft = true, accent = C.teal}) => {
  const p = usePop(at, 13, 160);
  const slideX = (1 - Math.min(p, 1)) * (fromLeft ? -260 : 260);
  const w = Math.max(440, Math.max(title.length * 20, subtitle.length * 14) + 74);

  return (
    <g transform={`translate(${x + slideX} ${y})`} opacity={Math.min(Math.max(p, 0) * 2.5, 1)}>
      <rect x={-w / 2} y={-64} width={w} height={128} rx={24} fill="rgba(11, 17, 32, 0.88)" stroke={accent} strokeWidth={3.5} />
      <rect x={-w / 2 + 16} y={-40} width={10} height={80} rx={5} fill={accent} />
      <text x={-w / 2 + 42} y={-10} fontFamily={FONT} fontWeight={700} fontSize={31} fill={accent}>
        {title}
      </text>
      <text x={-w / 2 + 42} y={32} fontFamily={FONT} fontWeight={700} fontSize={23} fill={C.white}>
        {subtitle}
      </text>
    </g>
  );
};