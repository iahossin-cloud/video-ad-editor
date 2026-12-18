import React from 'react';
import {Composition} from 'remotion';
import {FPS, totalFrames} from './common';
import {V1} from './V1';
import {V2} from './V2';
import {V3} from './V3';
import {V4} from './V4';
import {V5} from './V5';
import v1 from './specs/v1.json';
import v2 from './specs/v2.json';
import v3 from './specs/v3.json';
import v4 from './specs/v4.json';
import v5 from './specs/v5.json';

const c = {width: 2160, height: 3840, fps: FPS};
export const Root: React.FC = () => <>
  <Composition id="V1" component={V1} {...c} durationInFrames={totalFrames(v1)} />
  <Composition id="V2" component={V2} {...c} durationInFrames={totalFrames(v2)} />
  <Composition id="V3" component={V3} {...c} durationInFrames={totalFrames(v3)} />
  <Composition id="V4" component={V4} {...c} durationInFrames={totalFrames(v4)} />
  <Composition id="V5" component={V5} {...c} durationInFrames={totalFrames(v5)} />
</>;
