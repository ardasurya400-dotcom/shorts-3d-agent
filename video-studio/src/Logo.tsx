import React from 'react';
import {LOGO_PATHS} from './logoPaths';
import {C} from './lib';

export const Logo: React.FC = () => (
  <div style={{position: 'absolute', top: 58, right: 56, background: C.ink, borderRadius: 30, padding: '14px 22px', display: 'flex'}}>
    <svg width={190} height={66} viewBox="215 240 385 130">
      {LOGO_PATHS.map((p, i) => (
        <path key={i} d={p.d} fill="#69d1ce" fillRule={p.evenodd ? 'evenodd' : 'nonzero'} />
      ))}
    </svg>
  </div>
);