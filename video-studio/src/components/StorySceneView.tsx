import React from 'react';
import { interpolate, spring, useVideoConfig } from 'remotion';
import { BackdropStyle, ScenePlan } from '../types';

const BACKDROPS: Record<BackdropStyle, string> = {
  desk_teal: 'radial-gradient(circle at 50% 45%, #c7dde6 0%, #8fb1c2 65%, #5c7d8f 100%)',
  deep_navy: 'radial-gradient(circle at 50% 38%, #16325c 0%, #0b1b36 65%, #061022 100%)',
  grid_blueprint: 'radial-gradient(circle at 50% 50%, #102a54 0%, #071630 100%)',
  warm_cream: 'radial-gradient(circle at 50% 45%, #f5ebd6 0%, #d9c49e 70%, #b39970 100%)',
};

export const StorySceneView: React.FC<{
  scene: ScenePlan;
  localFrame: number;
  durationFrames: number;
}> = ({ scene, localFrame, durationFrames }) => {
  const { fps } = useVideoConfig();
  const localSec = localFrame / fps;
  const progress = Math.min(1, localFrame / Math.max(1, durationFrames));

  const enter = spring({ frame: localFrame, fps, config: { damping: 18 } });

  const cam = scene.camera || { start_scale: 1, end_scale: 1.08, focus_x: 270, focus_y: 480 };
  const camScale = interpolate(progress, [0, 1], [cam.start_scale, cam.end_scale]);
  const shiftX = interpolate(progress, [0, 1], [0, (270 - cam.focus_x) * camScale]);
  const shiftY = interpolate(progress, [0, 1], [0, (480 - cam.focus_y) * camScale]);

  let ax = 270;
  let ay = 480;
  let aScale = 1;
  if (scene.actor_move) {
    const m = scene.actor_move;
    const t = interpolate(localSec, [m.start_sec, Math.max(m.start_sec + 0.1, m.end_sec)], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    ax = interpolate(t, [0, 1], [m.from_x, m.to_x]);
    const hop = m.hop_height ? Math.abs(Math.sin(t * Math.PI * 3)) * m.hop_height : 0;
    ay = interpolate(t, [0, 1], [m.from_y, m.to_y]) - hop;
    aScale = spring({ frame: localFrame - Math.floor(m.start_sec * fps), fps, config: { damping: 12 } });
  }

  const drawOffset = interpolate(localFrame, [4, 42], [500, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const svgVars = {
    '--ax': `${ax}px`,
    '--ay': `${ay}px`,
    '--ascale': `${aScale}`,
    '--bob': `${Math.sin(localFrame * 0.12) * 5}px`,
    '--draw': `${drawOffset}`,
  } as React.CSSProperties;

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        background: BACKDROPS[scene.backdrop] || BACKDROPS.deep_navy,
        overflow: 'hidden',
        opacity: interpolate(enter, [0, 1], [0.4, 1]),
      }}
    >
      {(scene.backdrop === 'grid_blueprint' || scene.backdrop === 'deep_navy') && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundImage:
              'linear-gradient(rgba(148,163,184,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(148,163,184,0.08) 1px, transparent 1px)',
            backgroundSize: '54px 54px',
          }}
        />
      )}

      <div
        style={{
          ...svgVars,
          position: 'absolute',
          left: 270,
          top: 480,
          width: 540,
          height: 960,
          transformOrigin: 'center center',
          transform: `translate(${shiftX * 2}px, ${shiftY * 2}px) scale(${2 * camScale})`,
        }}
      >
        {scene.svg_scene && (
          <div style={{ position: 'absolute', inset: 0 }} dangerouslySetInnerHTML={{ __html: scene.svg_scene }} />
        )}

        <svg viewBox="0 0 540 960" style={{ position: 'absolute', inset: 0, width: 540, height: 960, pointerEvents: 'none' }}>
          {(scene.pulses || []).map((p, idx) => {
            if (localSec < p.delay_sec) return null;
            const age = localSec - p.delay_sec;
            const r1 = interpolate(age % 1.2, [0, 1.2], [6, 36]);
            const op1 = interpolate(age % 1.2, [0, 1.2], [0.9, 0]);
            const col = p.color || '#F97316';
            return (
              <g key={`p-${idx}`}>
                <circle cx={p.x} cy={p.y} r={r1} fill="none" stroke={col} strokeWidth={3} opacity={op1} />
                <circle cx={p.x} cy={p.y} r={10} fill={col} stroke="#FFFFFF" strokeWidth={2.5} />
              </g>
            );
          })}

          {(scene.callouts || []).map((c, idx) => {
            if (localSec < c.delay_sec) return null;
            const f = Math.floor((localSec - c.delay_sec) * fps);
            const s = spring({ frame: f, fps, config: { damping: 14 } });
            const lx = interpolate(s, [0, 1], [c.target_x, c.label_x]);
            const ly = interpolate(s, [0, 1], [c.target_y, c.label_y]);
            return (
              <g key={`c-${idx}`} opacity={s}>
                <line x1={c.target_x} y1={c.target_y} x2={lx} y2={ly} stroke="#0F172A" strokeWidth={4} />
                <line x1={c.target_x} y1={c.target_y} x2={lx} y2={ly} stroke="#FFFFFF" strokeWidth={2} />
                <circle cx={c.target_x} cy={c.target_y} r={5} fill="#38BDF8" stroke="#0F172A" strokeWidth={2} />
              </g>
            );
          })}
        </svg>

        {(scene.callouts || []).map((c, idx) => {
          if (localSec < c.delay_sec) return null;
          const f = Math.floor((localSec - c.delay_sec) * fps);
          const s = spring({ frame: f, fps, config: { damping: 14 } });
          return (
            <div
              key={`lbl-${idx}`}
              style={{
                position: 'absolute',
                left: c.label_x,
                top: c.label_y,
                transform: `translate(-50%, -50%) scale(${s})`,
                backgroundColor: '#FFFFFF',
                color: '#0F172A',
                border: '2px solid #0F172A',
                borderRadius: 999,
                padding: '4px 12px',
                fontSize: 13,
                fontWeight: 800,
                whiteSpace: 'nowrap',
                boxShadow: '0 4px 12px rgba(0,0,0,0.28)',
                fontFamily: 'Inter, system-ui, sans-serif',
              }}
            >
              • {c.label}
            </div>
          );
        })}

        {scene.timeline_nodes && scene.timeline_nodes.length > 0 && (
          <div
            style={{
              position: 'absolute',
              left: 36,
              right: 36,
              bottom: 220,
              backgroundColor: 'rgba(15, 35, 70, 0.92)',
              border: '2px solid rgba(56, 189, 248, 0.35)',
              borderRadius: 16,
              padding: '14px 18px',
              display: 'flex',
              justifyContent: 'space-around',
              alignItems: 'center',
              fontFamily: 'Inter, system-ui, sans-serif',
            }}
          >
            {scene.timeline_nodes.map((n, idx) => {
              const s = spring({
                frame: Math.max(0, localFrame - Math.floor(n.delay_sec * fps)),
                fps,
                config: { damping: 12 },
              });
              const bg = n.color === 'cyan' ? '#38BDF8' : '#F97316';
              return (
                <div key={idx} style={{ textAlign: 'center', transform: `scale(${s})`, opacity: s }}>
                  <div
                    style={{
                      width: 28,
                      height: 28,
                      margin: '0 auto',
                      borderRadius: '50%',
                      backgroundColor: bg,
                      border: '2px solid #FFFFFF',
                      color: '#FFFFFF',
                      fontSize: 13,
                      fontWeight: 900,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    {idx + 1}
                  </div>
                  <div style={{ color: '#E2E8F0', fontSize: 11, fontWeight: 700, marginTop: 6 }}>
                    {n.label}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {scene.center_headline && (
          <div
            style={{
              position: 'absolute',
              left: 28,
              right: 28,
              bottom: 260,
              textAlign: 'center',
              fontFamily: 'Inter, system-ui, sans-serif',
              color: '#FFFFFF',
              fontSize: 28,
              fontWeight: 900,
              lineHeight: 1.2,
              textShadow: '0 4px 16px rgba(0,0,0,0.85)',
              transform: `scale(${enter})`,
            }}
          >
            {scene.center_headline}
          </div>
        )}
      </div>
    </div>
  );
};