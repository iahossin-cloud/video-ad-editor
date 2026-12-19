import React from 'react';
import {Img, interpolate, staticFile} from 'remotion';
import {C, Center, Full, clamp, ease, easeIn, life, sp, toAr, useFonts, useT} from './common';

// V3 «اسألهم» — testimonials. Font: PNU. Bib name cards + word-highlight subtitles.
const F = 'PNU';

type Chunk = {a: number; b: number; text: string; times?: number[]};

/** word-highlight subtitle: spoken words white, current word lime, coming words dim */
const Sub: React.FC<{t: number; c: Chunk; y?: number}> = ({t, c, y = 2560}) => {
  const o = life(t, c.a, c.b, 0.12, 0.12);
  if (o <= 0) return null;
  const ws = c.text.split(' ');
  // per-word start times: given, or spread by character length
  let times = c.times;
  if (!times || times.length !== ws.length) {
    const L = ws.reduce((s, w) => s + w.length + 1, 0);
    const span = (c.b - c.a) * 0.88; let acc = 0;
    times = ws.map((w) => { const st = c.a + 0.05 + (acc / L) * span; acc += w.length + 1; return st; });
  }
  const lift = interpolate(t, [c.a, c.a + 0.25], [24, 0], {...clamp, easing: ease});
  return <Center y={y}>
    <div style={{opacity: o, transform: `translateY(${lift}px)`, maxWidth: 1820, display: 'flex', flexWrap: 'wrap',
      justifyContent: 'center', gap: '6px 30px', direction: 'rtl', padding: '26px 54px 40px', borderRadius: 34,
      background: 'rgba(21,18,46,0.62)'}}>
      {ws.map((w, i) => {
        const st = times![i]; const en = i + 1 < ws.length ? times![i + 1] : c.b;
        const active = t >= st && t < en; const done = t >= en;
        const pop = active ? interpolate(t, [st, st + 0.12], [1.08, 1], clamp) : 1;
        return <span key={i} style={{fontFamily: F, fontWeight: 700, fontSize: 118, lineHeight: 1.45,
          color: active ? C.lime : done ? C.white : 'rgba(255,255,255,0.5)', transform: `scale(${pop})`, display: 'inline-block'}}>{w}</span>;
      })}
    </div>
  </Center>;
};

/** race-bib style name card */
const Bib: React.FC<{t: number; a: number; b: number; num: string; name?: string; line: string}> = ({t, a, b, num, name, line}) => {
  if (t < a || t >= b) return null;
  const inn = sp(t, a, {damping: 15, mass: 0.7, stiffness: 160});
  const out = interpolate(t, [b - 0.3, b], [0, 1], {...clamp, easing: easeIn});
  const rot = interpolate(inn, [0, 1], [-9, -3]);
  return <div style={{position: 'absolute', top: 330, right: 120, width: 820, transformOrigin: 'top right',
    transform: `translateX(${(1 - inn) * 500 + out * 700}px) rotate(${rot}deg)`, opacity: 1 - out}}>
    <div style={{background: '#FAFAF7', borderRadius: 30, overflow: 'hidden', boxShadow: '0 24px 60px rgba(0,0,0,0.45)'}}>
      <div style={{height: 70, background: C.purple, display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '0 34px', direction: 'ltr'}}>
        <div style={{width: 22, height: 22, borderRadius: 11, background: '#FAFAF7'}} />
        <div style={{fontFamily: F, fontWeight: 700, fontSize: 36, color: C.lime, letterSpacing: 2, whiteSpace: 'nowrap', lineHeight: 1}}>REx · RUNNING EXPERIMENT</div>
        <div style={{width: 22, height: 22, borderRadius: 11, background: '#FAFAF7'}} />
      </div>
      <div style={{padding: '10px 40px 34px', direction: 'rtl', textAlign: 'center'}}>
        <div style={{fontFamily: F, fontWeight: 700, fontSize: 250, color: C.ink, lineHeight: 1.05, direction: 'ltr'}}>{num}</div>
        {name && <div style={{fontFamily: F, fontWeight: 700, fontSize: 96, color: C.indigo, lineHeight: 1.2}}>{name}</div>}
        <div style={{display: 'inline-block', marginTop: 14, background: C.lime, color: C.ink, fontFamily: F, fontWeight: 700,
          fontSize: 62, padding: '6px 36px 14px', borderRadius: 18}}>{line}</div>
      </div>
    </div>
  </div>;
};

/** big kinetic statement */
const Big: React.FC<{t: number; a: number; b: number; l1: string; l2: string; hit: number}> = ({t, a, b, l1, l2, hit}) => {
  const o = life(t, a, b, 0.15, 0.2);
  if (o <= 0) return null;
  const s2 = t >= hit ? interpolate(sp(t, hit, {damping: 11, mass: 0.5, stiffness: 260}), [0, 1], [1.6, 1]) : 0;
  return <Center y={2050} style={{opacity: o}}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 170, color: C.white, textShadow: '0 8px 30px rgba(0,0,0,0.5)',
      transform: `translateY(${interpolate(t, [a, a + 0.3], [40, 0], {...clamp, easing: ease})}px)`}}>{l1}</div>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 250, color: C.ink, background: C.lime, padding: '0 60px 30px',
      borderRadius: 30, marginTop: 20, transform: `scale(${s2})`, lineHeight: 1.3}}>{l2}</div>
  </Center>;
};

const Tag: React.FC<{t: number}> = ({t}) => {
  const o = life(t, 0.1, 5.2, 0.3, 0.3);
  if (o <= 0) return null;
  return <div style={{position: 'absolute', top: 300, left: 130, opacity: o, display: 'flex', alignItems: 'center', gap: 22,
    transform: `translateX(${interpolate(t, [0.1, 0.5], [-60, 0], {...clamp, easing: ease})}px)`}}>
    <div style={{width: 26, height: 26, borderRadius: 13, background: '#FF3B30', opacity: 0.5 + 0.5 * Math.round((Math.sin(t * 6) + 1) / 2)}} />
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 86, color: C.white, background: 'rgba(21,18,46,0.62)',
      padding: '4px 40px 16px', borderRadius: 20}}>اسألهم</div>
  </div>;
};

const subs: Chunk[] = [
  {a: 0.08, b: 2.15, text: 'أنا لاعبة محترفة بنادي الصفا...', times: [0.13, 0.33, 0.91, 1.43, 1.67]},
  {a: 2.15, b: 3.42, text: 'لعبة تايكوندو.', times: [2.17, 2.55]},
  {a: 3.42, b: 5.28, text: 'يعني ما لي علاقة بالجري', times: [3.43, 3.79, 3.97, 4.37, 4.71]},
  {a: 5.3, b: 6.45, text: 'بس الحمد لله شاركت', times: [5.3, 5.47, 5.83, 6.09]},
  {a: 7.8, b: 9.82, text: 'وجدًا فخورة بهالإنجاز', times: [7.81, 8.21, 8.53]},
  {a: 11.45, b: 15.3, text: 'أول مرة أجي صفوى...'},
  {a: 15.35, b: 18.6, text: 'وخلّصت السباق بالمركز الأول'},
  {a: 20.7, b: 22.4, text: 'تنظيم ممتاز...'},
  {a: 22.42, b: 24.96, text: 'ما توقعت هالمستوى من التنظيم'},
  {a: 24.98, b: 28.95, text: 'وكرم الناس والأجواء الإيجابية'},
  {a: 31.1, b: 33.7, text: 'أنا دايم أشارك في سباقات جري كثيرة،'},
  {a: 33.7, b: 36.0, text: 'بس أول مرة أشارك في نادي الصفا'},
  {a: 36.1, b: 38.7, text: 'وأنصحكم إذا كان أول سباق لكم،'},
  {a: 38.7, b: 40.3, text: 'فهو مناسب'},
  {a: 40.4, b: 42.52, text: 'يعطيكم العافية على التنظيم الرهيب هذا'},
  {a: 42.7, b: 46.85, text: 'صراحة كانت التجربة خيالية'},
];

const EndCard: React.FC<{t: number}> = ({t}) => {
  const a = 49.95;
  const bg = interpolate(t, [a - 0.1, a + 0.4], [0, 1], {...clamp, easing: ease});
  if (t < a - 0.1) return null;
  const it = (d: number) => ({opacity: interpolate(t, [a + d, a + d + 0.35], [0, 1], clamp),
    transform: `translateY(${interpolate(t, [a + d, a + d + 0.5], [50, 0], {...clamp, easing: ease})}px)`});
  return <Full>
    <Full style={{opacity: bg, background: `linear-gradient(165deg, ${C.ink} 0%, ${C.indigo} 60%, ${C.purple} 100%)`}} />
    <Center y={1000}>
      <div style={{...it(0.2), fontFamily: F, fontWeight: 700, fontSize: 210, color: C.white, lineHeight: 1.2}}>سباقك الأول؟</div>
      <div style={{...it(0.45), fontFamily: F, fontWeight: 700, fontSize: 210, color: C.ink, background: C.lime,
        padding: '0 70px 34px', borderRadius: 34, lineHeight: 1.3, marginTop: 10}}>يبدأ هنا</div>
      <Img src={staticFile('rex_logo_cut.png')} style={{...it(0.8), width: 820, marginTop: 160}} />
      <div style={{...it(1.05), fontFamily: F, fontWeight: 700, fontSize: 104, color: C.white, marginTop: 90, direction: 'ltr'}}>www.sport-rex.com</div>
      <div style={{...it(1.2), fontFamily: F, fontWeight: 400, fontSize: 86, color: C.grey, marginTop: 16, direction: 'ltr'}}>@rex.sport400</div>
    </Center>
  </Full>;
};

export const V3: React.FC = () => {
  useFonts([
    {family: F, file: 'PNU-Regular.ttf', weight: '400'},
    {family: F, file: 'PNU-Bold.ttf', weight: '700'},
  ]);
  const t = useT();
  return <Full style={{fontFamily: F}}>
    <Tag t={t} />
    <Bib t={t} a={0.5} b={5.15} num="290" name="مريم" line={`الأولى · ${toAr(5)} كم`} />
    <Big t={t} a={6.4} b={7.78} l1="وأخذت" l2="المركز الأول" hit={7.17} />
    <Bib t={t} a={11.6} b={16.2} num="230" line={`المركز الأول · ${toAr(5)} كم`} />
    {subs.map((c, i) => <Sub key={i} t={t} c={c} />)}
    {/* grid */}
    {(() => {
      const a = 47.1, b = 50.0; const o = life(t, a, b, 0.2, 0.15);
      if (o <= 0) return null;
      return <Center y={1700} style={{opacity: o}}>
        <div style={{fontFamily: F, fontWeight: 700, fontSize: 190, color: C.ink, background: C.lime, padding: '0 70px 34px',
          borderRadius: 34, lineHeight: 1.3, transform: `scale(${interpolate(sp(t, a), [0, 1], [0.6, 1])})`,
          boxShadow: '0 20px 60px rgba(0,0,0,0.45)'}}>جرّبها بنفسك</div>
      </Center>;
    })()}
    <EndCard t={t} />
  </Full>;
};
