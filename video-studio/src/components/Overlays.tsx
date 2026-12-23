import React, { useMemo } from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { ScenePlan, WordTimestamp } from '../types';

export const Overlays: React.FC<{
  activeScene: ScenePlan;
  sceneLocalFrame: number;
  words: WordTimestamp[];
  channelName?: string;
}> = ({ activeScene, sceneLocalFrame, words, channelName = 'STORY Q' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentTime = frame / fps;

  const pillAnim = spring({ frame: sceneLocalFrame, fps, config: { damping: 16 } });

  const wordChunks = useMemo(() => {
    const chunks: WordTimestamp[][] = [];
    for (let i = 0; i < words.length; i += 4) chunks.push(words.slice(i, i + 4));
    return chunks;
  }, [words]);

  const activeChunk = wordChunks.find(
    (chunk) => currentTime >= chunk[0].start - 0.05 && currentTime <= chunk[chunk.length - 1].end + 0.25
  );

  return (
    <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Kapsul Bab Kiri Atas (ala STORY Q) */}
      <div
        style={{
          position: 'absolute',
          top: 72,
          left: 44,
          display: 'inline-flex',
          alignItems: 'center',
          gap: 14,
          backgroundColor: 'rgba(11, 22, 42, 0.88)',
          border: '2px solid rgba(56, 189, 248, 0.45)',
          borderRadius: 999,
          padding: '14px 28px',
          transform: `scale(${pillAnim})`,
          boxShadow: '0 8px 24px rgba(0,0,0,0.35)',
        }}
      >
        <div style={{ width: 14, height: 14, borderRadius: '50%', backgroundColor: '#38BDF8', boxShadow: '0 0 10px #38BDF8' }} />
        <span style={{ color: '#F8FAFC', fontSize: 30, fontWeight: 800 }}>
          {activeScene.pill_title}
        </span>
      </div>

      {/* Watermark Channel Kanan Atas */}
      <div
        style={{
          position: 'absolute',
          top: 78,
          right: 48,
          color: 'rgba(255, 255, 255, 0.82)',
          fontSize: 32,
          fontWeight: 900,
          letterSpacing: 1.5,
          textShadow: '0 3px 12px rgba(0,0,0,0.45)',
        }}
      >
        {channelName}
      </div>

      {/* Subtitle Ringkas di Paling Bawah (tidak menutupi visual tengah) */}
      {activeChunk && (
        <div style={{ position: 'absolute', bottom: 110, left: 48, right: 48, display: 'flex', justifyContent: 'center' }}>
          <div style={{ backgroundColor: 'rgba(10, 18, 36, 0.84)', padding: '10px 20px', borderRadius: 16, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '6px 10px' }}>
            {activeChunk.map((w, idx) => {
              const isActive = currentTime >= w.start && currentTime <= w.end;
              return (
                <span key={idx} style={{ fontSize: 34, fontWeight: 800, padding: '2px 8px', borderRadius: 8, backgroundColor: isActive ? '#FACC15' : 'transparent', color: isActive ? '#0F172A' : '#F8FAFC' }}>
                  {w.word}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};