import React, {useMemo} from 'react';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {interpolate, useVideoConfig} from 'remotion';

const CameraRig: React.FC<{progress: number}> = ({progress}) => {
  const {camera} = useThree();
  const angle = interpolate(progress, [0, 1], [-0.25, 0.25]);
  camera.position.set(Math.sin(angle) * 5.2, interpolate(progress, [0, 1], [0.4, -0.3]), Math.cos(angle) * 5.2);
  camera.lookAt(0, 0, 0);
  return null;
};

const Floating3DParticles: React.FC<{t: number}> = ({t}) => {
  const pts = useMemo(
    () =>
      Array.from({length: 22}).map((_, i) => ({
        x: Math.sin(i * 1.9) * 2.8,
        y: (i % 7) * 0.7 - 2.1,
        z: Math.cos(i * 2.3) * 1.8,
        size: 0.03 + (i % 3) * 0.015,
        speed: 0.6 + (i % 4) * 0.25,
      })),
    []
  );

  return (
    <group>
      {pts.map((p, idx) => (
        <mesh key={idx} position={[p.x, p.y + Math.sin(t * p.speed + idx) * 0.25, p.z]} rotation={[t, t * 0.7, 0]}>
          <octahedronGeometry args={[p.size, 0]} />
          <meshStandardMaterial color={idx % 2 === 0 ? '#ffe49a' : '#69d1ce'} emissive={idx % 2 === 0 ? '#f59e0b' : '#0d9488'} emissiveIntensity={0.8} />
        </mesh>
      ))}
    </group>
  );
};

export const Scene3D: React.FC<{localFrame: number; durationFrames: number}> = ({localFrame, durationFrames}) => {
  const {width, height, fps} = useVideoConfig();
  const progress = Math.min(1, localFrame / Math.max(1, durationFrames));
  const t = localFrame / fps;

  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      <ThreeCanvas width={width} height={height} dpr={1} gl={{alpha: true}} camera={{fov: 45, near: 0.1, far: 100}}>
        <CameraRig progress={progress} />
        <ambientLight intensity={1.2} />
        <Floating3DParticles t={t} />
      </ThreeCanvas>
    </div>
  );
};