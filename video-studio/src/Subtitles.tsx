import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import timing from './timing.json';
import {C, FONT} from './lib';

const COLORS = [C.yellow, C.teal, C.coral, '#C9B6F2'];

type W = {w: string; s: number; e: number};
type Sent = {text: string; start: number; end: number; highlight?: string[]; words: W[]};
type Chunk = {words: W[]; hl: string[]; start: number; end: number};

const chunks: Chunk[] = [];
(timing.sentences as Sent[]).forEach((sent) => {
  const hl = (sent.highlight || []).map((x) => x.toLowerCase());
  let cur: W[] = [];
  const flush = (endT: number) => {
    if (cur.length) chunks.push({words: cur, hl, start: cur[0].s, end: endT});
    cur = [];
  };
  sent.words.forEach((w) => {
    const len = cur.map((x) => x.w).join(' ').length + w.w.length + 1;
    if (cur.length && len > 42) flush(w.s);
    cur.push(w);
  });
  flush(sent.end + 0.12);
});

export const Subtitles: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  const ch = chunks.find((c) => t >= c.start - 0.02 && t < c.end);
  if (!ch) return null;
  const local = Math.min((t - ch.start) / 0.12, 1);
  let k = 0;

  return (
    <div
      style={{
        position: 'absolute',
        left: 72,
        right: 72,
        bottom: 145,
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
      }}
    >
      <div
        style={{
          background: 'rgba(15, 23, 42, 0.72)',
          border: '1px solid rgba(255, 255, 255, 0.14)',
          borderRadius: 20,
          padding: '12px 24px',
          maxWidth: 820,
          textAlign: 'center',
          fontFamily: FONT,
          fontWeight: 700,
          fontSize: 38,
          lineHeight: 1.32,
          color: C.white,
          transform: `scale(${0.96 + 0.04 * local})`,
          opacity: local,
          boxShadow: '0 8px 24px rgba(0, 0, 0, 0.3)',
        }}
      >
        {ch.words.map((w, i) => {
          const cleanW = w.w.replace(/[.,!?]/g, '').toLowerCase();
          const isHl = ch.hl.includes(w.w.toLowerCase()) || ch.hl.includes(cleanW);
          const col = isHl ? COLORS[k++ % COLORS.length] : C.white;
          return (
            <span key={i} style={{color: col}}>
              {w.w}{' '}
            </span>
          );
        })}
      </div>
    </div>
  );
};