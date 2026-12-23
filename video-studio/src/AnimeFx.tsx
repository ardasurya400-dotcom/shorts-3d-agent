import React, {useMemo} from 'react';
import {useCurrentFrame} from 'remotion';

export const AnimeSpeedLines: React.FC<{active: boolean; color?: string}> = ({
  active,
  color = 'rgba(255, 255, 255, 0.28)',
}) => {
  const f = useCurrentFrame();
  if (!active) return null;

  const lines = useMemo(
    () =>
      Array.from({length: 28}).map((_, i) => ({
        angle: (i / 28) * 360,
        inner: 380 + (i % 4) * 55,
        width: 3 + (i % 3) * 3,
      })),
    []
  );

  return (
    <svg viewBox="0 0 1080 1920" style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      <g transform={`translate(540 900) rotate(${(f % 4) * 3.5})`}>
        {lines.map((l, idx) => {
          const jitter = Math.sin(f * 1.9 + idx) * 28;
          const r1 = l.inner + jitter;
          const r2 = 1200;
          const rad = (l.angle * Math.PI) / 180;
          return (
            <line
              key={idx}
              x1={Math.cos(rad) * r1}
              y1={Math.sin(rad) * r1}
              x2={Math.cos(rad) * r2}
              y2={Math.sin(rad) * r2}
              stroke={color}
              strokeWidth={l.width}
              strokeLinecap="round"
            />
          );
        })}
      </g>
    </svg>
  );
};

export const AnimeParticles: React.FC<{mode?: 'sakura' | 'spark'}> = ({mode = 'spark'}) => {
  const f = useCurrentFrame();
  const pts = useMemo(
    () =>
      Array.from({length: 16}).map((_, i) => ({
        x0: (i * 173) % 1080,
        y0: (i * 291) % 1920,
        speedY: 2.2 + (i % 4) * 1.1,
        sway: 24 + (i % 3) * 14,
        size: 7 + (i % 4) * 4,
      })),
    []
  );

  return (
    <svg viewBox="0 0 1080 1920" style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {pts.map((p, idx) => {
        const y = (p.y0 + f * p.speedY) % 1980 - 30;
        const x = p.x0 + Math.sin(f * 0.06 + idx) * p.sway;
        return mode === 'sakura' ? (
          <ellipse
            key={idx}
            cx={x}
            cy={y}
            rx={p.size}
            ry={p.size * 0.6}
            fill="#fbcfe8"
            opacity={0.75}
            transform={`rotate(${f * 2 + idx * 30} ${x} ${y})`}
          />
        ) : (
          <circle key={idx} cx={x} cy={y} r={p.size * 0.55} fill="#fef08a" opacity={0.65} />
        );
      })}
    </svg>
  );
};