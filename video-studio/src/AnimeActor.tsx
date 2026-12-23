import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {useA} from './lib';
import timing from './timing.json';

export type AnimeMood = 'happy' | 'explain' | 'shock' | 'think' | 'proud';
export type AnimePose = 'wave' | 'explain' | 'point_up' | 'think' | 'shock' | 'proud';

interface AnimeActorProps {
  x?: number;
  y?: number;
  scale?: number;
  mood?: AnimeMood;
  pose?: AnimePose;
  glasses?: boolean;
  jacketColor?: string;
  enterFrom?: 'left' | 'right' | 'bottom';
}

export const AnimeActor: React.FC<AnimeActorProps> = ({
  x = 540,
  y = 1140,
  scale = 1.65,
  mood = 'happy',
  pose = 'explain',
  glasses = true,
  jacketColor = '#1E293B',
  enterFrom = 'bottom',
}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const absT = useA();
  const localT = f / fps;

  // Lip-sync otomatis mengikuti setiap kata di timing.json
  const isSpeaking = (timing.sentences as Array<{words: Array<{s: number; e: number}>}>).some((sent) =>
    sent.words.some((w) => absT >= w.s && absT <= w.e)
  );

  // Kedipan mata otomatis tiap ~3 detik
  const blinkCycle = f % 92;
  const eyeScaleY =
    blinkCycle >= 84 && blinkCycle <= 89
      ? interpolate(blinkCycle, [84, 86.5, 89], [1, 0.08, 1])
      : 1;

  // Animasi masuk + bernapas + anggukan bicara
  const enter = spring({frame: f, fps, config: {damping: 14, stiffness: 150}});
  const enterOffsetX = enterFrom === 'left' ? (1 - enter) * -320 : enterFrom === 'right' ? (1 - enter) * 320 : 0;
  const enterOffsetY = enterFrom === 'bottom' ? (1 - enter) * 240 : 0;
  const breathY = 1 + Math.sin(localT * 3.1) * 0.015;
  const headBob = isSpeaking ? Math.sin(localT * 14) * 3.5 : Math.sin(localT * 2.4) * 1.5;
  const shockShake = mood === 'shock' && localT < 0.6 ? Math.sin(localT * 45) * 12 * (1 - localT / 0.6) : 0;

  // Gerak tangan sesuai pose
  const gesture = isSpeaking ? Math.sin(localT * 7.5) * 10 : Math.sin(localT * 2.5) * 4;
  let leftArmRot = 18;
  let rightArmRot = -18;
  if (pose === 'wave') {
    rightArmRot = -125 + Math.sin(localT * 10) * 20;
  } else if (pose === 'explain') {
    rightArmRot = -68 + gesture;
    leftArmRot = 26 - gesture * 0.4;
  } else if (pose === 'point_up') {
    rightArmRot = -142 + Math.sin(localT * 5) * 6;
  } else if (pose === 'think') {
    rightArmRot = -112 + Math.sin(localT * 2) * 3;
    leftArmRot = 30;
  } else if (pose === 'shock') {
    leftArmRot = 128 + Math.sin(localT * 18) * 8;
    rightArmRot = -128 - Math.sin(localT * 18) * 8;
  }

  // Bukaan mulut saat bicara
  const mouthOpen = isSpeaking ? 4 + Math.abs(Math.sin(localT * 21)) * 13 : 0;
  const ink = '#0F172A';

  return (
    <g
      transform={`translate(${x + enterOffsetX + shockShake} ${y + enterOffsetY}) scale(${scale}, ${scale * breathY})`}
      opacity={Math.min(enter * 2.5, 1)}
    >
      {/* Bayangan halus di bawah tubuh */}
      <ellipse cx={0} cy={145} rx={120} ry={22} fill="rgba(0,0,0,0.28)" />

      {/* Lengan Kiri */}
      <g transform={`translate(-76 28) rotate(${leftArmRot})`}>
        <rect x={-18} y={0} width={36} height={112} rx={18} fill={jacketColor} stroke={ink} strokeWidth={5} />
        <circle cx={0} cy={114} r={17} fill="#FFE0C8" stroke={ink} strokeWidth={5} />
      </g>

      {/* Lengan Kanan */}
      <g transform={`translate(76 28) rotate(${rightArmRot})`}>
        <rect x={-18} y={0} width={36} height={112} rx={18} fill={jacketColor} stroke={ink} strokeWidth={5} />
        <circle cx={0} cy={114} r={17} fill="#FFE0C8" stroke={ink} strokeWidth={5} />
      </g>

      {/* Tubuh / Jaket Anime */}
      <path
        d="M-84,155 L-76,34 Q-72,6 0,6 Q72,6 76,34 L84,155 Z"
        fill={jacketColor}
        stroke={ink}
        strokeWidth={5.5}
        strokeLinejoin="round"
      />
      {/* Kemeja & Dasi/Kerah */}
      <polygon points="-28,8 28,8 0,74" fill="#F8FAFC" stroke={ink} strokeWidth={4.5} strokeLinejoin="round" />
      <polygon points="-9,18 9,18 12,70 0,88 -12,70" fill="#EF4444" stroke={ink} strokeWidth={3.5} />

      {/* Kepala Anime (Ikut Mengangguk Saat Bicara) */}
      <g transform={`translate(0 ${headBob})`}>
        {/* Leher */}
        <rect x={-18} y={-14} width={36} height={32} rx={10} fill="#F5C9AA" stroke={ink} strokeWidth={4.5} />

        {/* Telinga */}
        <ellipse cx={-74} cy={-56} rx={12} ry={18} fill="#FFE0C8" stroke={ink} strokeWidth={4.5} />
        <ellipse cx={74} cy={-56} rx={12} ry={18} fill="#FFE0C8" stroke={ink} strokeWidth={4.5} />

        {/* Wajah Dagu Anime */}
        <path
          d="M-74,-82 C-76,-22 -48,14 0,20 C48,14 76,-22 74,-82 C72,-142 -72,-142 -74,-82 Z"
          fill="#FFE0C8"
          stroke={ink}
          strokeWidth={5.5}
          strokeLinejoin="round"
        />
        {/* Rona Pipi Anime */}
        <ellipse cx={-44} cy={-38} rx={12} ry={6} fill="#FDA4AF" opacity={0.55} />
        <ellipse cx={44} cy={-38} rx={12} ry={6} fill="#FDA4AF" opacity={0.55} />

        {/* Mata Anime (Dengan Kedip Alami) */}
        {[-30, 30].map((ex, idx) => (
          <g key={idx} transform={`translate(${ex} -64) scale(1 ${eyeScaleY})`}>
            <ellipse cx={0} cy={0} rx={16} ry={19} fill="#FFFFFF" stroke={ink} strokeWidth={4} />
            <ellipse cx={0} cy={2} rx={10} ry={14} fill="#1D4ED8" />
            <circle cx={0} cy={3} r={5.5} fill={ink} />
            <circle cx={-4} cy={-5} r={4.5} fill="#FFFFFF" />
            <circle cx={5} cy={7} r={2.2} fill="#FFFFFF" />
            <path d="M-19,-10 Q0,-23 19,-10" fill="none" stroke={ink} strokeWidth={6} strokeLinecap="round" />
          </g>
        ))}

        {/* Kacamata Opsional */}
        {glasses && (
          <g fill="none" stroke="#1E293B" strokeWidth={4.5}>
            <rect x={-52} y={-84} width={44} height={38} rx={10} />
            <rect x={8} y={-84} width={44} height={38} rx={10} />
            <line x1={-8} y1={-66} x2={8} y2={-66} />
          </g>
        )}

        {/* Alis Ekspresif */}
        {mood === 'think' ? (
          <>
            <path d="M-46,-98 Q-30,-106 -14,-98" fill="none" stroke={ink} strokeWidth={5} strokeLinecap="round" />
            <path d="M14,-94 L46,-102" fill="none" stroke={ink} strokeWidth={5} strokeLinecap="round" />
          </>
        ) : mood === 'shock' ? (
          <>
            <path d="M-46,-106 Q-30,-118 -14,-106" fill="none" stroke={ink} strokeWidth={5} strokeLinecap="round" />
            <path d="M14,-106 Q30,-118 46,-106" fill="none" stroke={ink} strokeWidth={5} strokeLinecap="round" />
          </>
        ) : (
          <>
            <path d="M-46,-96 Q-30,-104 -14,-96" fill="none" stroke={ink} strokeWidth={5} strokeLinecap="round" />
            <path d="M14,-96 Q30,-104 46,-96" fill="none" stroke={ink} strokeWidth={5} strokeLinecap="round" />
          </>
        )}

        {/* Hidung Simpel Anime */}
        <path d="M-2,-46 L2,-38" stroke={ink} strokeWidth={4} strokeLinecap="round" />

        {/* Mulut (Lip-Sync Nyata Saat Bicara!) */}
        {isSpeaking ? (
          <ellipse cx={0} cy={-12} rx={13} ry={mouthOpen} fill="#7F1D1D" stroke={ink} strokeWidth={4} />
        ) : mood === 'shock' ? (
          <ellipse cx={0} cy={-12} rx={11} ry={14} fill="#7F1D1D" stroke={ink} strokeWidth={4} />
        ) : mood === 'think' ? (
          <line x1={-12} y1={-12} x2={12} y2={-15} stroke={ink} strokeWidth={4.5} strokeLinecap="round" />
        ) : (
          <path d="M-15,-16 Q0,-2 15,-16" fill="none" stroke={ink} strokeWidth={4.5} strokeLinecap="round" />
        )}

        {/* Rambut Anime Berlayer */}
        <path
          d="M-82,-74 C-88,-132 -45,-162 0,-162 C45,-162 88,-132 82,-74 C76,-98 58,-112 46,-92 C36,-116 14,-126 2,-94 C-14,-128 -36,-118 -46,-92 C-60,-112 -74,-98 -82,-74 Z"
          fill="#1E293B"
          stroke={ink}
          strokeWidth={5.5}
          strokeLinejoin="round"
        />
        <path d="M-40,-134 Q0,-148 38,-130" fill="none" stroke="#475569" strokeWidth={5} strokeLinecap="round" />

        {/* Tetes Keringat Kaget (khusus mood shock) */}
        {mood === 'shock' && (
          <path d="M62,-102 Q72,-82 62,-72 Q52,-82 62,-102 Z" fill="#38BDF8" stroke={ink} strokeWidth={3.5} />
        )}
      </g>
    </g>
  );
};