import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, Img, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, Easing,
} from 'remotion';

// Round-2 REX reels: one data-driven overlay renderer, 30 fps, laid out on a
// 2160x3840 canvas and rendered at --scale=0.5 (1080x1920). Same caption
// language as round 1: PNU, slam words, word-highlight subtitles, lime boxes.
export const FPS = 30;
const F = 'PNU';
export const C = {
  purple: '#90278E', indigo: '#2E3191', lime: '#B1D135', green: '#009345',
  grey: '#E4E4E3', ink: '#15122E', white: '#FFFFFF',
};
// green highlight: room under the baseline for Arabic lower dots
const LIME_BOX: React.CSSProperties = {padding: '0.06em 0.3em 0.26em', lineHeight: 1.42};
const shadow = '0 14px 40px rgba(0,0,0,0.45), 0 4px 10px rgba(0,0,0,0.35)';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const easeIn = Easing.bezier(0.64, 0, 0.78, 0);
const life = (t: number, a: number, b: number, fi = 0.25, fo = 0.2) =>
  Math.min(interpolate(t, [a, a + fi], [0, 1], {...clamp, easing: ease}),
    interpolate(t, [b - fo, b], [1, 0], {...clamp, easing: easeIn}));
const sp = (t: number, a: number, cfg: object = {damping: 14, mass: 0.6, stiffness: 180}) =>
  spring({frame: Math.max(0, (t - a) * FPS), fps: FPS, config: cfg as never});
const toAr = (s: string) => s.replace(/[0-9]/g, (d) => '٠١٢٣٤٥٦٧٨٩'[+d]);

const Center: React.FC<{y: number; children: React.ReactNode; style?: React.CSSProperties}> = ({y, children, style}) => (
  <div style={{position: 'absolute', left: 0, right: 0, top: y, display: 'flex', flexDirection: 'column',
    alignItems: 'center', direction: 'rtl', ...style}}>{children}</div>
);

let fontsLoaded = false;
const useFonts = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    if (fontsLoaded) { continueRender(h); return; }
    Promise.all([['PNU-Regular.ttf', '400'], ['PNU-Bold.ttf', '700']].map(async ([f, w]) => {
      const ff = new FontFace(F, `url(${staticFile('fonts/' + f)})`, {weight: w});
      await ff.load(); document.fonts.add(ff);
    })).then(() => { fontsLoaded = true; continueRender(h); }).catch((e) => { console.error(e); continueRender(h); });
  }, [h]);
};

type Item = {type: string; a: number; b: number; [k: string]: any};

/** word that slams in from a bigger scale */
const Slam: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, text, size = 260, color = C.white, y = 1300, out = 'fade', box} = it;
  const from = it.from_ ?? 1.8;
  if (t < a || t >= b) return null;
  const s = sp(t, a, {damping: 13, mass: 0.5, stiffness: 260});
  const sc = interpolate(s, [0, 1], [from, 1]);
  const o = interpolate(t, [a, a + 0.07], [0, 1], clamp);
  const k = interpolate(t, [b - 0.18, b], [0, 1], {...clamp, easing: easeIn});
  const outT = out === 'up' ? `translateY(${-k * 260}px)` : out === 'zoom' ? `scale(${1 + k * 0.6})` : '';
  const boxed = box ? {background: box === true ? C.lime : box, color: C.ink, ...LIME_BOX,
    borderRadius: size * 0.14, textShadow: 'none', boxShadow: '0 20px 60px rgba(0,0,0,0.4)'} : {};
  return <Center y={y}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: size, color, lineHeight: 1.08, textShadow: shadow,
      transform: `scale(${sc}) ${outT}`, opacity: o * (1 - k), whiteSpace: 'nowrap', ...boxed}}>{toAr(text)}</div>
  </Center>;
};

/** lime underline that draws right->left */
const Bar: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, y, w = 900} = it;
  if (t < a || t >= b) return null;
  const p = interpolate(t, [a, a + 0.3], [0, 1], {...clamp, easing: ease});
  const o = interpolate(t, [b - 0.15, b], [1, 0], clamp);
  return <div style={{position: 'absolute', top: y, right: (2160 - w) / 2, width: w * p, height: 22, background: C.lime,
    borderRadius: 11, opacity: o, boxShadow: '0 6px 20px rgba(0,0,0,0.35)'}} />;
};

/** word-highlight subtitle (spoken words white, current lime, coming dim) */
const Sub: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, text, y = 2620, size = 118} = it;
  const o = life(t, a, b, 0.12, 0.12);
  if (o <= 0) return null;
  const ws: string[] = text.split(' ');
  let times: number[] = it.times;
  if (!times || times.length !== ws.length) {
    const L = ws.reduce((s, w) => s + w.length + 1, 0);
    const span = (b - a) * 0.88; let acc = 0;
    times = ws.map((w) => { const st = a + 0.05 + (acc / L) * span; acc += w.length + 1; return st; });
  }
  const lift = interpolate(t, [a, a + 0.25], [24, 0], {...clamp, easing: ease});
  return <Center y={y}>
    <div style={{opacity: o, transform: `translateY(${lift}px)`, maxWidth: 1820, display: 'flex', flexWrap: 'wrap',
      justifyContent: 'center', gap: '6px 30px', direction: 'rtl', padding: '26px 54px 40px', borderRadius: 34,
      background: 'rgba(21,18,46,0.62)'}}>
      {ws.map((w, i) => {
        const st = times[i]; const en = i + 1 < ws.length ? times[i + 1] : b;
        const active = t >= st && t < en; const done = t >= en;
        const pop = active ? interpolate(t, [st, st + 0.12], [1.08, 1], clamp) : 1;
        return <span key={i} style={{fontFamily: F, fontWeight: 700, fontSize: size, lineHeight: 1.45,
          color: active ? C.lime : done ? C.white : 'rgba(255,255,255,0.5)', transform: `scale(${pop})`,
          display: 'inline-block'}}>{toAr(w)}</span>;
      })}
    </div>
  </Center>;
};

/** two-line statement: white line, then lime box that pops on `hit` */
const Big: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, l1, l2, hit = a + 0.4, y = 2050, s1 = 170, s2 = 250} = it;
  const o = life(t, a, b, 0.15, 0.2);
  if (o <= 0) return null;
  const k = t >= hit ? interpolate(sp(t, hit, {damping: 11, mass: 0.5, stiffness: 260}), [0, 1], [1.6, 1]) : 0;
  return <Center y={y} style={{opacity: o}}>
    {l1 && <div style={{fontFamily: F, fontWeight: 700, fontSize: s1, color: C.white, textShadow: '0 8px 30px rgba(0,0,0,0.5)',
      transform: `translateY(${interpolate(t, [a, a + 0.3], [40, 0], {...clamp, easing: ease})}px)`, whiteSpace: 'nowrap'}}>{toAr(l1)}</div>}
    <div style={{fontFamily: F, fontWeight: 700, fontSize: s2, color: C.ink, background: C.lime, ...LIME_BOX,
      borderRadius: 30, marginTop: 20, transform: `scale(${k})`, whiteSpace: 'nowrap',
      boxShadow: '0 20px 60px rgba(0,0,0,0.4)'}}>{toAr(l2)}</div>
  </Center>;
};

/** stacked excuse chips that get struck through and fly off */
const Chips: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, items, strike, y = 1500} = it;
  if (t < a || t >= b) return null;
  const fly = interpolate(t, [b - 0.3, b], [0, 1], {...clamp, easing: easeIn});
  return <Center y={y} style={{gap: 40}}>
    {items.map((c: {t: number; text: string}, i: number) => {
      if (t < c.t) return <div key={i} style={{height: 190}} />;
      const s = interpolate(sp(t, c.t, {damping: 12, mass: 0.5, stiffness: 240}), [0, 1], [0.4, 1]);
      const rot = [-3, 2.5, -2][i % 3];
      const st = strike != null ? interpolate(t, [strike + i * 0.08, strike + i * 0.08 + 0.22], [0, 1], {...clamp, easing: ease}) : 0;
      return <div key={i} style={{position: 'relative', transform: `rotate(${rot}deg) scale(${s}) translateX(${fly * (i % 2 ? -1 : 1) * 1400}px)`,
        opacity: 1 - fly}}>
        <div style={{fontFamily: F, fontWeight: 700, fontSize: 130, color: C.ink, background: 'rgba(255,255,255,0.94)',
          padding: '4px 64px 30px', borderRadius: 30, whiteSpace: 'nowrap', boxShadow: '0 18px 50px rgba(0,0,0,0.4)',
          opacity: 1 - st * 0.35}}>{c.text}</div>
        <div style={{position: 'absolute', left: -30, right: -30, top: '50%', height: 22, marginTop: -6, background: C.lime,
          borderRadius: 11, transformOrigin: 'right center', transform: `scaleX(${st}) rotate(${-rot}deg)`,
          boxShadow: '0 6px 16px rgba(0,0,0,0.35)'}} />
      </div>;
    })}
  </Center>;
};

/** small top label (blinking dot) */
const Tag: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, text, speaker} = it;
  const o = life(t, a, b, 0.3, 0.3);
  if (o <= 0) return null;
  return <div style={{position: 'absolute', top: 300, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: o,
    transform: `translateY(${interpolate(t, [a, a + 0.4], [-40, 0], {...clamp, easing: ease})}px)`}}>
    <div style={{display: 'flex', alignItems: 'center', gap: 28, background: 'rgba(21,18,46,0.62)', padding: '10px 48px 22px',
      borderRadius: 24, direction: 'rtl'}}>
      {speaker ? <Speaker t={t} /> : <div style={{width: 26, height: 26, borderRadius: 13, background: '#FF3B30',
        opacity: 0.5 + 0.5 * Math.round((Math.sin(t * 6) + 1) / 2)}} />}
      <div style={{fontFamily: F, fontWeight: 700, fontSize: 92, color: C.white}}>{toAr(text)}</div>
    </div>
  </div>;
};

/** speaker icon drawn in CSS with pulsing waves */
const Speaker: React.FC<{t: number}> = ({t}) => <div style={{position: 'relative', width: 120, height: 90, marginTop: 14, direction: 'ltr'}}>
  <div style={{position: 'absolute', left: 0, top: 28, width: 26, height: 34, background: C.lime, borderRadius: 4}} />
  <div style={{position: 'absolute', left: 14, top: 6, width: 0, height: 0, borderTop: '39px solid transparent',
    borderBottom: '39px solid transparent', borderRight: `40px solid ${C.lime}`, transform: 'scaleX(-1)'}} />
  {[0, 1].map((k) => {
    const p = ((t * 1.6 + k * 0.5) % 1);
    return <div key={k} style={{position: 'absolute', left: 52 + k * 22, top: 45 - (24 + k * 14), width: 24 + k * 14, height: 2 * (24 + k * 14),
      borderRadius: '0 100px 100px 0', border: `8px solid ${C.lime}`, borderLeft: 'none', opacity: 1 - p * 0.7}} />;
  })}
</div>;

/** headline in the sky area above the subject (CTA zone) */
const TopCta: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, l1, l2, y = 420} = it;
  const o = life(t, a, b, 0.2, 0.2);
  if (o <= 0) return null;
  const k2 = it.hit != null && t >= it.hit ? interpolate(sp(t, it.hit), [0, 1], [0.5, 1]) : it.hit != null ? 0 : 1;
  return <Center y={y} style={{opacity: o}}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 190, color: C.white, textShadow: shadow, whiteSpace: 'nowrap',
      transform: `translateY(${interpolate(t, [a, a + 0.35], [50, 0], {...clamp, easing: ease})}px)`}}>{toAr(l1)}</div>
    {l2 && <div style={{fontFamily: F, fontWeight: 700, fontSize: 230, color: C.ink, background: C.lime, ...LIME_BOX,
      borderRadius: 32, marginTop: 24, transform: `scale(${k2})`, whiteSpace: 'nowrap',
      boxShadow: '0 20px 60px rgba(0,0,0,0.4)'}}>{toAr(l2)}</div>}
  </Center>;
};

/** end card: dark brand gradient, optional two-line line, unmodified logo, CTA, site, IG */
const End: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, l1, l2, cta = 'سجّل الحين', bgTo = 0.92} = it;
  if (t < a) return null;
  const bg = interpolate(t, [a, a + 0.45], [0, bgTo], {...clamp, easing: ease});
  const hit = a + 0.15;
  const el = (d: number) => ({opacity: interpolate(t, [hit + d, hit + d + 0.3], [0, 1], clamp),
    transform: `translateY(${interpolate(t, [hit + d, hit + d + 0.45], [60, 0], {...clamp, easing: ease})}px)`});
  const ls = interpolate(sp(t, hit + (l2 ? 0.45 : 0), {damping: 12, mass: 0.6, stiffness: 220}), [0, 1], [1.6, 1]);
  const lo = interpolate(t, [hit + (l2 ? 0.45 : 0), hit + (l2 ? 0.5 : 0.06)], [0, 1], clamp);
  return <AbsoluteFill>
    <AbsoluteFill style={{background: `linear-gradient(170deg, rgba(21,18,46,${bg * 0.85}) 0%, rgba(21,18,46,${bg}) 50%, rgba(46,49,145,${bg}) 100%)`}} />
    <Center y={l2 ? 760 : 1050}>
      {l1 && <div style={{...el(0), fontFamily: F, fontWeight: 700, fontSize: 170, color: C.white, lineHeight: 1.2, paddingBottom: 40, whiteSpace: 'nowrap'}}>{toAr(l1)}</div>}
      {l2 && <div style={{...el(0.15), fontFamily: F, fontWeight: 700, fontSize: 200, color: C.ink, background: C.lime,
        ...LIME_BOX, borderRadius: 32, marginTop: 14, whiteSpace: 'nowrap'}}>{toAr(l2)}</div>}
      <Img src={staticFile('rex_logo_cut.png')} style={{width: 900, marginTop: l2 ? 150 : 0, transform: `scale(${ls})`, opacity: lo}} />
      <div style={{...el(l2 ? 0.75 : 0.35), fontFamily: F, fontWeight: 700, fontSize: 200, color: C.lime, marginTop: 110, lineHeight: 1.1}}>{cta}</div>
      <div style={{...el(l2 ? 0.9 : 0.5), fontFamily: F, fontWeight: 700, fontSize: 112, color: C.white, marginTop: 40, direction: 'ltr', letterSpacing: 2}}>www.sport-rex.com</div>
      <div style={{...el(l2 ? 1.0 : 0.62), display: 'flex', alignItems: 'center', gap: 30, marginTop: 30, direction: 'ltr'}}>
        <div style={{width: 88, height: 88, borderRadius: 26, border: `9px solid ${C.white}`, position: 'relative'}}>
          <div style={{position: 'absolute', inset: 16, borderRadius: 40, border: `9px solid ${C.white}`}} />
          <div style={{position: 'absolute', right: 9, top: 9, width: 12, height: 12, borderRadius: 6, background: C.white}} />
        </div>
        <div style={{fontFamily: F, fontWeight: 400, fontSize: 104, color: C.white}}>@rex.sport400</div>
      </div>
    </Center>
  </AbsoluteFill>;
};


/** race-bib name card (round-1 style) */
const Bib: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, num, line} = it;
  if (t < a || t >= b) return null;
  const inn = sp(t, a, {damping: 15, mass: 0.7, stiffness: 160});
  const out = interpolate(t, [b - 0.3, b], [0, 1], {...clamp, easing: easeIn});
  const rot = interpolate(inn, [0, 1], [-9, -3]);
  return <div style={{position: 'absolute', top: 330, right: 120, width: 760, transformOrigin: 'top right',
    transform: `translateX(${(1 - inn) * 500 + out * 700}px) rotate(${rot}deg)`, opacity: 1 - out}}>
    <div style={{background: '#FAFAF7', borderRadius: 30, overflow: 'hidden', boxShadow: '0 24px 60px rgba(0,0,0,0.45)'}}>
      <div style={{height: 70, background: C.purple, display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '0 34px', direction: 'ltr'}}>
        <div style={{width: 22, height: 22, borderRadius: 11, background: '#FAFAF7'}} />
        <div style={{fontFamily: F, fontWeight: 700, fontSize: 34, color: C.lime, letterSpacing: 2, whiteSpace: 'nowrap', lineHeight: 1}}>REx · RUNNING EXPERIMENT</div>
        <div style={{width: 22, height: 22, borderRadius: 11, background: '#FAFAF7'}} />
      </div>
      <div style={{padding: '10px 40px 34px', direction: 'rtl', textAlign: 'center'}}>
        <div style={{fontFamily: F, fontWeight: 700, fontSize: 230, color: C.ink, lineHeight: 1.05, direction: 'ltr'}}>{num}</div>
        <div style={{display: 'inline-block', marginTop: 14, background: C.lime, color: C.ink, fontFamily: F, fontWeight: 700,
          fontSize: 62, ...LIME_BOX, borderRadius: 18, whiteSpace: 'nowrap'}}>{line}</div>
      </div>
    </div>
  </div>;
};


/** name tag that hangs above a person's head: name + small bib pill + pointer */
const Name: React.FC<{t: number; it: Item}> = ({t, it}) => {
  const {a, b, name, num, y = 700, size = 150, x = 0} = it;
  const o = life(t, a, b, 0.25, 0.25);
  if (o <= 0) return null;
  const k = interpolate(sp(t, a, {damping: 14, mass: 0.6, stiffness: 200}), [0, 1], [0.6, 1]);
  return <Center y={y} style={{opacity: o, transform: `translateX(${x}px) scale(${k})`, transformOrigin: 'center bottom'}}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: size, color: C.white, textShadow: shadow, lineHeight: 1.25,
      whiteSpace: 'nowrap'}}>{name}</div>
    {num && <div style={{fontFamily: F, fontWeight: 700, fontSize: size * 0.5, color: C.ink, background: C.lime,
      ...LIME_BOX, borderRadius: 18, marginTop: 6, direction: 'ltr', boxShadow: '0 10px 30px rgba(0,0,0,0.35)'}}>{num}</div>}
    <div style={{width: 0, height: 0, marginTop: 14, borderLeft: '30px solid transparent', borderRight: '30px solid transparent',
      borderTop: `34px solid ${C.lime}`, filter: 'drop-shadow(0 6px 10px rgba(0,0,0,0.35))'}} />
  </Center>;
};

const MAP: Record<string, React.FC<{t: number; it: Item}>> = {slam: Slam, bar: Bar, sub: Sub, big: Big, chips: Chips, tag: Tag, top: TopCta, end: End, bib: Bib, name: Name};

export const totalFrames = (spec: {segments: {dur: number}[]}) =>
  Math.round(spec.segments.reduce((a, s) => a + s.dur, 0) * FPS);

export const RV: React.FC<{spec: {ov: Item[]}}> = ({spec}) => {
  useFonts();
  const t = useCurrentFrame() / FPS;
  // small white logo, top right, for the whole reel; it gives way to the full logo on the end screen
  const endAt = Math.min(...spec.ov.filter((it) => it.type === 'end').map((it) => it.a), 1e9);
  const wm = interpolate(t, [endAt - 0.05, endAt + 0.25], [0.9, 0], clamp);
  return <AbsoluteFill style={{fontFamily: F}}>
    {spec.ov.map((it, i) => { const K = MAP[it.type]; return K ? <K key={i} t={t} it={it} /> : null; })}
    {wm > 0 && <Img src={staticFile('rex_logo_white.png')} style={{position: 'absolute', top: 215, right: 110, width: 400,
      opacity: wm, filter: 'drop-shadow(0 4px 14px rgba(0,0,0,0.25))'}} />}
  </AbsoluteFill>;
};
