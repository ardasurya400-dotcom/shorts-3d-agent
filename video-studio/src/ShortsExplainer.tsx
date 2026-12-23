import React from 'react';
import { AbsoluteFill, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Audio } from '@remotion/media';
import { StorySceneView } from './components/StorySceneView';
import { Overlays } from './components/Overlays';
import planData from './data/video_plan.json';
import { VideoPlan } from './types';

const plan = planData as unknown as VideoPlan;

export const ShortsExplainer: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentTime = frame / fps;

  const activeScene =
    plan.scenes.find((s) => currentTime >= s.start_sec && currentTime < s.start_sec + s.duration_sec) ||
    plan.scenes[plan.scenes.length - 1];

  const sceneStartFrame = Math.floor(activeScene.start_sec * fps);
  const sceneLocalFrame = Math.max(0, frame - sceneStartFrame);
  const sceneDurationFrames = Math.max(1, Math.floor(activeScene.duration_sec * fps));

  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/bgm.mp3')} volume={0.14} loop />
      {plan.has_audio && <Audio src={staticFile('voiceover.mp3')} volume={1} />}

      {/* SFX sinkron saat pindah scene, tap ripple, & callout muncul */}
      {plan.scenes.map((s, idx) => {
        const startF = Math.floor(s.start_sec * fps);
        return (
          <React.Fragment key={s.id}>
            {idx > 0 && (
              <Sequence from={startF} durationInFrames={15}>
                <Audio src={staticFile('audio/whoosh.mp3')} volume={0.35} />
              </Sequence>
            )}
            {(s.pulses || []).map((p, pIdx) => (
              <Sequence key={`sp-${pIdx}`} from={startF + Math.floor(p.delay_sec * fps)} durationInFrames={10}>
                <Audio src={staticFile('audio/pop.mp3')} volume={0.42} />
              </Sequence>
            ))}
            {(s.callouts || []).map((c, cIdx) => (
              <Sequence key={`sc-${cIdx}`} from={startF + Math.floor(c.delay_sec * fps)} durationInFrames={10}>
                <Audio src={staticFile('audio/pop.mp3')} volume={0.28} />
              </Sequence>
            ))}
          </React.Fragment>
        );
      })}

      <StorySceneView scene={activeScene} localFrame={sceneLocalFrame} durationFrames={sceneDurationFrames} />
      <Overlays
        activeScene={activeScene}
        sceneLocalFrame={sceneLocalFrame}
        words={plan.words}
        channelName={plan.channel_name || 'STORY Q'}
      />
    </AbsoluteFill>
  );
};