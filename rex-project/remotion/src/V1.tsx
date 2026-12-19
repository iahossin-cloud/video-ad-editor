import React from 'react';
import {Img, interpolate, staticFile} from 'remotion';
import {C, Center, Full, Show, clamp, ease, easeIn, life, rnd, sp, toAr, useFonts, useT} from './common';

// V1 «دورك الجمعة الجاية» — POV / kinetic. Font: PNU.
const F = 'PNU';
const shadow = '0 14px 40px rgba(0,0,0,0.45), 0 4px 10px rgba(0,0,0,0.35)';

/** a word that slams in from big scale, with a tiny overshoot */
const Slam: React.FC<{t: number; a: number; b: number; size: number; color?: string; y: number; from?: number; children: React.ReactNode; out?: 'up' | 'fade' | 'zoom'}> =
  ({t, a, b, size, color = C.white, y, from = 1.9, children, out = 'fade'}) => {
    if (t < a || t >= b) return null;
    const s = sp(t, a, {damping: 13, mass: 0.5, stiffness: 260});
    const sc = interpolate(s, [0, 1], [from, 1]);
    const o = interpolate(t, [a, a + 0.06], [0, 1], clamp);
    const k = interpolate(t, [b - 0.16, b], [0, 1], {...clamp, easing: easeIn});
    const outT = out === 'up' ? `translateY(${-k * 260}px)` : out === 'zoom' ? `scale(${1 + k * 0.6})` : '';
    return (
      <Center y={y}>
        <div style={{fontFamily: F, fontSize: size, color, lineHeight: 1.05, textShadow: shadow,
          transform: `scale(${sc}) ${outT}`, opacity: o * (1 - k), whiteSpace: 'nowrap'}}>{children}</div>
      </Center>
    );
  };

/** lime underline bar that draws right->left */
const Bar: React.FC<{t: number; a: number; b: number; y: number; w: number}> = ({t, a, b, y, w}) => {
  if (t < a || t >= b) return null;
  const p = interpolate(t, [a, a + 0.3], [0, 1], {...clamp, easing: ease});
  const o = interpolate(t, [b - 0.15, b], [1, 0], clamp);
  return <div style={{position: 'absolute', top: y, right: (2160 - w) / 2, width: w * p, height: 22, background: C.lime,
    borderRadius: 11, opacity: o, boxShadow: '0 6px 20px rgba(0,0,0,0.35)'}} />;
};

const Countdown: React.FC<{t: number}> = ({t}) => {
  const nums = [[4.21, '٣'], [4.67, '٢'], [5.13, '١']] as const;
  return <>{nums.map(([a, n], i) => {
    const b = a + 0.46;
    if (t < a || t >= b) return null;
    const p = (t - a) / 0.46;
    const sc = interpolate(p, [0, 0.25, 1], [1.5, 1, 0.92], {...clamp, easing: ease});
    const o = interpolate(p, [0, 0.08, 0.75, 1], [0, 1, 1, 0], clamp);
    return <Center key={i} y={1080}>
      <div style={{fontFamily: F, fontSize: 1100, lineHeight: 1, color: 'transparent',
        WebkitTextStroke: `16px ${i === 2 ? C.lime : C.white}`, transform: `scale(${sc})`, opacity: o,
        filter: 'drop-shadow(0 10px 30px rgba(0,0,0,0.5))'}}>{n}</div>
    </Center>;
  })}</>;
};

/** «انطلق» with impact shake */
const Go: React.FC<{t: number}> = ({t}) => {
  const a = 5.6, b = 7.2;
  if (t < a || t >= b) return null;
  const d = t - a;
  const amp = Math.max(0, 1 - d / 0.45) * 26;
  const i = Math.floor(d * 60);
  const dx = (rnd(i) - 0.5) * 2 * amp, dy = (rnd(i + 99) - 0.5) * 2 * amp;
  const sc = interpolate(sp(t, a, {damping: 10, mass: 0.5, stiffness: 300}), [0, 1], [2.6, 1]);
  const o = Math.min(interpolate(d, [0, 0.04], [0, 1], clamp), interpolate(t, [b - 0.2, b], [1, 0], clamp));
  return <Center y={1350}>
    <div style={{fontFamily: F, fontSize: 470, color: C.lime, lineHeight: 1, transform: `translate(${dx}px,${dy}px) scale(${sc})`,
      opacity: o, textShadow: '0 18px 50px rgba(0,0,0,0.55)'}}>انطلق</div>
  </Center>;
};

/** points counter */
const Points: React.FC<{t: number}> = ({t}) => {
  const a = 15.95, b = 19.45, mid = 17.7;
  if (t < a || t >= b) return null;
  const o = life(t, a, b, 0.2, 0.2);
  const n1 = Math.round(interpolate(t, [a + 0.15, a + 0.85], [0, 20], {...clamp, easing: ease}));
  const n2 = Math.round(interpolate(t, [mid + 0.1, mid + 0.8], [20, 50], {...clamp, easing: ease}));
  const second = t >= mid;
  const pop = second ? interpolate(sp(t, mid), [0, 1], [1.25, 1]) : interpolate(sp(t, a), [0, 1], [0.6, 1]);
  return <Center y={1950} style={{opacity: o}}>
    <div style={{fontFamily: F, fontSize: 520, lineHeight: 1, color: second ? C.lime : C.white, textShadow: shadow,
      transform: `scale(${pop})`, direction: 'ltr'}}>+{toAr(second ? n2 : n1)}</div>
    <div style={{fontFamily: F, fontSize: 150, color: C.white, marginTop: -10, textShadow: shadow}}>نقطة</div>
    <div style={{marginTop: 40, fontFamily: F, fontSize: 132, color: C.ink, background: second ? C.lime : C.white,
      padding: '18px 60px 30px', borderRadius: 26, transform: `scale(${interpolate(sp(t, second ? mid : a + 0.3), [0, 1], [0.7, 1])})`}}>
      {second ? 'للمركز الأول' : 'بمجرد ما تشارك'}
    </div>
  </Center>;
};

/** weekly ranking: three bars that re-order upward */
const Ranking: React.FC<{t: number}> = ({t}) => {
  const a = 19.6, b = 21.35;
  if (t < a || t >= b) return null;
  const o = life(t, a, b, 0.18, 0.18);
  const bars = [0.55, 0.8, 1.0];
  return <Center y={2080} style={{opacity: o}}>
    <div style={{fontFamily: F, fontSize: 190, color: C.white, textShadow: shadow, lineHeight: 1.1}}>ترتيبك يتحدّث</div>
    <div style={{fontFamily: F, fontSize: 190, color: C.lime, textShadow: shadow, lineHeight: 1.1}}>كل أسبوع</div>
    <div style={{display: 'flex', gap: 34, alignItems: 'flex-end', height: 300, marginTop: 40, direction: 'ltr'}}>
      {bars.map((h, i) => {
        const g = interpolate(t, [a + 0.15 + i * 0.12, a + 0.55 + i * 0.12], [0, 1], {...clamp, easing: ease});
        return <div key={i} style={{width: 90, height: 300 * h * g, background: i === 2 ? C.lime : 'rgba(255,255,255,0.85)', borderRadius: 14}} />;
      })}
      {/* up arrow drawn in CSS (PNU has no arrow glyph) */}
      <div style={{marginLeft: 20, width: 130, height: 200, display: 'flex', flexDirection: 'column', alignItems: 'center',
        filter: 'drop-shadow(0 8px 20px rgba(0,0,0,0.35))',
        transform: `translateY(${interpolate(t, [a + 0.5, a + 0.9], [60, 0], {...clamp, easing: ease})}px)`,
        opacity: interpolate(t, [a + 0.5, a + 0.7], [0, 1], clamp)}}>
        <div style={{width: 0, height: 0, borderLeft: '65px solid transparent', borderRight: '65px solid transparent', borderBottom: `90px solid ${C.lime}`}} />
        <div style={{width: 40, height: 110, background: C.lime, borderRadius: '0 0 8px 8px'}} />
      </div>
    </div>
  </Center>;
};

/** 7 rounds + next round */
const Rounds: React.FC<{t: number}> = ({t}) => {
  const a = 21.5, b = 26.4, sw = 23.95;
  if (t < a || t >= b) return null;
  const o = life(t, a, b, 0.25, 0.25);
  const second = t >= sw;
  return <Center y={1000} style={{opacity: o}}>
    <div style={{fontFamily: F, fontSize: 300, color: C.white, lineHeight: 1, textShadow: shadow,
      transform: `translateY(${interpolate(t, [a, a + 0.4], [80, 0], {...clamp, easing: ease})}px)`}}>
      {toAr(7)} جولات</div>
    <div style={{fontFamily: F, fontSize: 150, color: C.lime, textShadow: shadow, marginTop: 10}}>كل جمعة</div>
    <div style={{display: 'flex', gap: 34, marginTop: 60, direction: 'rtl'}}>
      {Array.from({length: 7}).map((_, i) => {
        const on = interpolate(t, [a + 0.3 + i * 0.09, a + 0.5 + i * 0.09], [0, 1], clamp);
        const done = i === 0; const next = i === 1 && second;
        const pulse = next ? 1 + 0.12 * Math.sin((t - sw) * 9) : 1;
        return <div key={i} style={{width: 120, height: 120, borderRadius: 60, transform: `scale(${on * pulse})`,
          background: done ? C.lime : next ? C.white : 'rgba(255,255,255,0.15)', border: `8px solid ${done ? C.lime : C.white}`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F, fontSize: 70,
          color: done || next ? C.ink : C.white}}>{toAr(i + 1)}</div>;
      })}
    </div>
    <div style={{marginTop: 90, height: 420, opacity: second ? interpolate(t, [sw, sw + 0.25], [0, 1], clamp) : 0,
      transform: `translateY(${second ? interpolate(t, [sw, sw + 0.4], [60, 0], {...clamp, easing: ease}) : 60}px)`,
      display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
      <div style={{fontFamily: F, fontSize: 110, color: C.white, textShadow: shadow}}>الجولة الجاية</div>
      <div style={{fontFamily: F, fontSize: 210, color: C.ink, background: C.lime, padding: '6px 70px 34px', borderRadius: 30, lineHeight: 1.15}}>تحدّي السرعة</div>
      <div style={{fontFamily: F, fontSize: 130, color: C.white, textShadow: shadow, marginTop: 24}}>الجمعة {toAr(25)} ديسمبر</div>
    </div>
  </Center>;
};

const EndCard: React.FC<{t: number}> = ({t}) => {
  const a = 34.9, hit = 35.14;
  if (t < a) return null;
  const bg = interpolate(t, [a, hit + 0.1], [0, 0.88], clamp);
  const ls = interpolate(sp(t, hit, {damping: 12, mass: 0.6, stiffness: 220}), [0, 1], [1.8, 1]);
  const lo = interpolate(t, [hit, hit + 0.06], [0, 1], clamp);
  const l2 = (d: number) => ({opacity: interpolate(t, [hit + d, hit + d + 0.3], [0, 1], clamp),
    transform: `translateY(${interpolate(t, [hit + d, hit + d + 0.45], [70, 0], {...clamp, easing: ease})}px)`});
  return <Full>
    <Full style={{background: `linear-gradient(180deg, rgba(21,18,46,${bg * 0.75}) 0%, rgba(21,18,46,${bg}) 45%, rgba(46,49,145,${bg * 0.9}) 100%)`}} />
    <Center y={1080}>
      <Img src={staticFile('rex_logo_cut.png')} style={{width: 1000, transform: `scale(${ls})`, opacity: lo}} />
      <div style={{...l2(0.35), fontFamily: F, fontSize: 250, color: C.lime, marginTop: 120, lineHeight: 1.1}}>سجّل الحين</div>
      <div style={{...l2(0.55), fontFamily: F, fontSize: 120, color: C.white, marginTop: 30, direction: 'ltr', letterSpacing: 2}}>www.sport-rex.com</div>
      <div style={{...l2(0.7), display: 'flex', alignItems: 'center', gap: 30, marginTop: 34, direction: 'ltr'}}>
        <div style={{width: 92, height: 92, borderRadius: 26, border: `9px solid ${C.white}`, position: 'relative'}}>
          <div style={{position: 'absolute', inset: 18, borderRadius: 40, border: `9px solid ${C.white}`}} />
        </div>
        <div style={{fontFamily: F, fontSize: 110, color: C.white}}>@rex.sport400</div>
      </div>
      <div style={{...l2(0.9), fontFamily: F, fontSize: 96, color: C.grey, marginTop: 70, opacity: 0.9 * interpolate(t, [hit + 0.9, hit + 1.2], [0, 1], clamp)}}>
        الجولة الجاية · الجمعة {toAr(25)} ديسمبر</div>
    </Center>
  </Full>;
};

export const V1: React.FC = () => {
  useFonts([
    {family: F, file: 'PNU-Regular.ttf', weight: '400'},
    {family: F, file: 'PNU-Bold.ttf', weight: '700'},
  ]);
  const t = useT();
  return <Full style={{fontFamily: F, fontWeight: 700}}>
    {/* hook */}
    <Slam t={t} a={0.14} b={2.33} y={1150} size={520} from={2.2}>أنت</Slam>
    <Slam t={t} a={0.60} b={2.33} y={1720} size={230} from={1.8}>على المضمار</Slam>
    <Slam t={t} a={1.07} b={2.33} y={2000} size={230} color={C.lime} from={1.8}>الجمعة الجاية</Slam>
    <Bar t={t} a={1.25} b={2.33} y={2290} w={900} />
    <Countdown t={t} />
    <Go t={t} />
    <Slam t={t} a={11.25} b={13.45} y={1300} size={260} out="up">للصغار</Slam>
    <Slam t={t} a={11.72} b={13.45} y={1600} size={260} color={C.lime} out="up">والكبار</Slam>
    <Slam t={t} a={13.62} b={15.75} y={1250} size={300} out="zoom">خط النهاية</Slam>
    <Points t={t} />
    <Ranking t={t} />
    <Rounds t={t} />
    <Slam t={t} a={26.62} b={29.7} y={330} size={210} from={1.3}>مو لازم تكون</Slam>
    <Slam t={t} a={27.1} b={29.7} y={560} size={300} color={C.lime} from={1.3}>محترف</Slam>
    <Slam t={t} a={29.85} b={33.4} y={1300} size={420} from={1.6} out="zoom">بس تعال</Slam>
    <EndCard t={t} />
  </Full>;
};
