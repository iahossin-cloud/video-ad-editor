import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, continueRender, delayRender, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig, Easing,
} from 'remotion';

export const FPS = 60;
export const C = {
  purple: '#90278E', indigo: '#2E3191', lime: '#B1D135', green: '#009345',
  grey: '#E4E4E3', ink: '#15122E', white: '#FFFFFF',
};

const loaded: Record<string, boolean> = {};
export const useFonts = (fonts: {family: string; file: string; weight?: string}[]) => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(fonts.map(async (f) => {
      const k = f.family + (f.weight || '');
      if (loaded[k]) return;
      const ff = new FontFace(f.family, `url(${staticFile('fonts/' + f.file)})`, {weight: f.weight || '400'});
      await ff.load();
      document.fonts.add(ff);
      loaded[k] = true;
    })).then(() => continueRender(h)).catch((e) => { console.error(e); continueRender(h); });
  }, [h]);
};

export const totalFrames = (spec: {segments: {dur: number}[]}) =>
  Math.round(spec.segments.reduce((a, s) => a + s.dur, 0) * FPS);

/** frame-exact segment start times (seconds), identical to rex.py timeline() */
export const segStarts = (spec: {segments: {dur: number}[]}) => {
  let t = 0; const out: number[] = [];
  for (const s of spec.segments) { out.push(Math.round(t * FPS) / FPS); t += s.dur; }
  out.push(Math.round(t * FPS) / FPS);
  return out;
};

export const toAr = (n: number | string) => String(n).replace(/[0-9]/g, (d) => '٠١٢٣٤٥٦٧٨٩'[+d]);

/** time helpers: t in seconds */
export const useT = () => useCurrentFrame() / FPS;
export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const ease = Easing.bezier(0.22, 1, 0.36, 1);
export const easeIn = Easing.bezier(0.64, 0, 0.78, 0);

/** 0..1 in, hold, 1..0 out */
export const life = (t: number, a: number, b: number, fi = 0.25, fo = 0.2) =>
  Math.min(interpolate(t, [a, a + fi], [0, 1], {...clamp, easing: ease}),
    interpolate(t, [b - fo, b], [1, 0], {...clamp, easing: easeIn}));

export const sp = (t: number, a: number, cfg: object = {damping: 14, mass: 0.6, stiffness: 180}) =>
  spring({frame: Math.max(0, (t - a) * FPS), fps: FPS, config: cfg as never});

export const Show: React.FC<{t: number; a: number; b: number; children: React.ReactNode}> = ({t, a, b, children}) =>
  t >= a && t < b ? <>{children}</> : null;

export const Center: React.FC<{y: number; children: React.ReactNode; style?: React.CSSProperties}> = ({y, children, style}) => (
  <div style={{position: 'absolute', left: 0, right: 0, top: y, display: 'flex', flexDirection: 'column',
    alignItems: 'center', direction: 'rtl', ...style}}>{children}</div>
);

/** deterministic pseudo random */
export const rnd = (i: number) => { const x = Math.sin(i * 12.9898) * 43758.5453; return x - Math.floor(x); };

export const Full = AbsoluteFill;
