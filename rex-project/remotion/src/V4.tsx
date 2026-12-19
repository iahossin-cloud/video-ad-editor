import React from 'react';
import {Img, interpolate, staticFile} from 'remotion';
import {C, Center, Full, clamp, ease, easeIn, life, sp, toAr, useFonts, useT} from './common';

// V4 «خلف كل سباق... نظام» — systems / HUD. Font: PNU.
const F = 'PNU';
const sh = '0 6px 24px rgba(0,0,0,0.55)';
const END = 45;
const PAD = 70;

/** persistent race clock + viewfinder corners */
const Hud: React.FC<{t: number}> = ({t}) => {
  const o = Math.min(interpolate(t, [0.05, 0.35], [0, 1], clamp), interpolate(t, [40.2, 40.6], [1, 0], clamp));
  if (o <= 0) return null;
  const ms = Math.floor(t * 100);
  const mm = String(Math.floor(ms / 6000)).padStart(2, '0');
  const ss = String(Math.floor((ms % 6000) / 100)).padStart(2, '0');
  const cc = String(ms % 100).padStart(2, '0');
  const corner = (pos: React.CSSProperties, r: number) => <div style={{position: 'absolute', width: 130, height: 130, ...pos,
    borderTop: `8px solid rgba(255,255,255,0.85)`, borderLeft: `8px solid rgba(255,255,255,0.85)`, transform: `rotate(${r}deg)`}} />;
  return <Full style={{opacity: o}}>
    {corner({top: 250, left: 90}, 0)}{corner({top: 250, right: 90}, 90)}
    {corner({bottom: 640, right: 90}, 180)}{corner({bottom: 640, left: 90}, 270)}
    <div style={{position: 'absolute', top: 300, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 26, background: 'rgba(21,18,46,0.6)', padding: '14px 40px',
        borderRadius: 22, direction: 'ltr', border: `3px solid rgba(177,209,53,0.6)`}}>
        <div style={{width: 24, height: 24, borderRadius: 12, background: C.lime, opacity: 0.4 + 0.6 * ((Math.floor(t * 2) % 2))}} />
        <div style={{fontFamily: F, fontWeight: 600, fontSize: 92, color: C.white, fontVariantNumeric: 'tabular-nums', letterSpacing: 4}}>
          {mm}:{ss}<span style={{color: C.lime}}>.{cc}</span></div>
      </div>
    </div>
  </Full>;
};

/** chapter callout with index number */
const Callout: React.FC<{t: number; a: number; b: number; idx?: string; text: string; sub?: string; y?: number}> =
  ({t, a, b, idx, text, sub, y = 2350}) => {
    if (t < a || t >= b) return null;
    const p = interpolate(t, [a, a + 0.35], [0, 1], {...clamp, easing: ease});
    const out = interpolate(t, [b - 0.18, b], [0, 1], {...clamp, easing: easeIn});
    const w = interpolate(t, [a, a + 0.4], [0, 1], {...clamp, easing: ease});
    const ps = interpolate(t, [a + 0.15, a + 0.5], [0, 1], {...clamp, easing: ease});
    return <div style={{position: 'absolute', top: y, right: 140, left: 140, direction: 'rtl', opacity: 1 - out,
      transform: `translateX(${-out * 120}px)`}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 26}}>
        {idx && <div style={{fontFamily: F, fontWeight: 700, fontSize: 70, color: C.ink, background: C.lime, padding: '2px 22px 8px',
          borderRadius: 14, transform: `scale(${p})`}}>{idx}</div>}
        <div style={{height: 6, width: 360 * w, background: C.lime, borderRadius: 3}} />
      </div>
      {/* PAD: room for PNU's tall ascenders/descenders inside the clip box, layout unchanged */}
      <div style={{overflow: 'hidden', marginTop: 14 - PAD, paddingTop: PAD, paddingBottom: PAD, marginBottom: -PAD}}>
        <div style={{fontFamily: F, fontWeight: 700, fontSize: 150, color: C.white, textShadow: sh, lineHeight: 1.3,
          transform: `translateY(calc(${(1 - p) * 110}% + ${(1 - p) * PAD * 1.3}px))`}}>{text}</div>
      </div>
      {sub && <div style={{overflow: 'hidden', marginTop: -PAD, paddingTop: PAD, paddingBottom: PAD, marginBottom: -PAD}}>
        <div style={{fontFamily: F, fontWeight: 400, fontSize: 92, color: C.lime, textShadow: sh, lineHeight: 1.35,
          transform: `translateY(calc(${(1 - ps) * 110}% + ${(1 - ps) * PAD * 1.3}px))`}}>{sub}</div>
      </div>}
    </div>;
  };

/** diagonal lane-line wipe used on chapter changes */
const LaneWipe: React.FC<{t: number; at: number}> = ({t, at}) => {
  const d = 0.42;
  if (t < at - d / 2 || t > at + d / 2) return null;
  const p = (t - (at - d / 2)) / d;
  const bars = [C.lime, C.white, C.indigo, C.lime];
  return <Full style={{overflow: 'hidden'}}>
    {bars.map((c, i) => {
      const x = interpolate(p, [0, 1], [-1800 - i * 260, 3200 - i * 260], {easing: ease});
      return <div key={i} style={{position: 'absolute', top: -600, left: x, width: 150 + (i % 2) * 90, height: 5200,
        background: c, transform: 'rotate(18deg)', opacity: 0.95}} />;
    })}
  </Full>;
};

const Hook: React.FC<{t: number}> = ({t}) => {
  if (t >= 2.6) return null;
  const s1 = interpolate(t, [0.1, 0.5], [0, 1], {...clamp, easing: ease});
  const s2 = interpolate(t, [0.9, 1.3], [0, 1], {...clamp, easing: ease});
  const out = interpolate(t, [2.4, 2.6], [0, 1], clamp);
  return <Center y={560} style={{opacity: 1 - out}}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 210, color: C.white, textShadow: sh, opacity: s1,
      letterSpacing: interpolate(s1, [0, 1], [40, 0])}}>كل ثانية...</div>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 250, color: C.lime, textShadow: sh, opacity: s2,
      transform: `scale(${interpolate(s2, [0, 1], [1.3, 1])})`}}>محسوبة</div>
  </Center>;
};

const Lap: React.FC<{t: number}> = ({t}) => {
  const a = 27.6, b = 29.45;
  const o = life(t, a, b, 0.2, 0.15);
  if (o <= 0) return null;
  const p = interpolate(t, [a + 0.1, a + 1.2], [11 / 12.5, 12 / 12.5], {...clamp, easing: ease});
  return <Center y={2250} style={{opacity: o}}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 140, color: C.white, textShadow: sh}}>
      لفة <span style={{color: C.lime}}>{toAr(12)}</span> من {toAr('12.5').replace('.', '٫')}</div>
    <div style={{width: 1500, height: 34, borderRadius: 17, background: 'rgba(255,255,255,0.25)', marginTop: 24, direction: 'rtl', overflow: 'hidden'}}>
      <div style={{width: `${p * 100}%`, height: '100%', background: C.lime, borderRadius: 17}} />
    </div>
    <div style={{fontFamily: F, fontWeight: 400, fontSize: 70, color: C.grey, marginTop: 14}}>{toAr(5)} كم · مضمار {toAr(400)} م</div>
  </Center>;
};

const Stats: React.FC<{t: number}> = ({t}) => {
  const a = 34.1, b = 36.45;
  const o = life(t, a, b, 0.2, 0.15);
  if (o <= 0) return null;
  const n1 = Math.round(interpolate(t, [a + 0.2, a + 0.9], [0, 10], {...clamp, easing: ease}));
  const n2 = Math.round(interpolate(t, [a + 0.35, a + 1.3], [0, 300], {...clamp, easing: ease}));
  const box = (n: number, label: string) => <div style={{background: 'rgba(21,18,46,0.7)', borderRadius: 30, padding: '20px 50px 30px',
    border: `4px solid ${C.lime}`, textAlign: 'center', minWidth: 640}}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 230, color: C.lime, lineHeight: 1.1}}>{toAr(n)}</div>
    <div style={{fontFamily: F, fontWeight: 600, fontSize: 96, color: C.white}}>{label}</div>
  </div>;
  return <Center y={2420} style={{opacity: o}}>
    <div style={{fontFamily: F, fontWeight: 600, fontSize: 110, color: C.white, textShadow: sh, marginBottom: 30}}>خلال عام</div>
    <div style={{display: 'flex', gap: 50, direction: 'rtl'}}>{box(n1, 'سباقات')}{box(n2, 'مشاركة')}</div>
  </Center>;
};

const EndCard: React.FC<{t: number}> = ({t}) => {
  const a = 40.4;
  if (t < a) return null;
  const bg = interpolate(t, [a, a + 0.5], [0, 0.9], clamp);
  const it = (d: number) => ({opacity: interpolate(t, [a + d, a + d + 0.35], [0, 1], clamp),
    transform: `translateY(${interpolate(t, [a + d, a + d + 0.5], [60, 0], {...clamp, easing: ease})}px)`});
  return <Full>
    <Full style={{background: `linear-gradient(180deg, rgba(21,18,46,${bg}) 0%, rgba(46,49,145,${bg}) 100%)`}} />
    <Center y={900}>
      <div style={{...it(0.2), fontFamily: F, fontWeight: 600, fontSize: 130, color: C.white, lineHeight: 1.3}}>من صفوى</div>
      <div style={{...it(0.6), fontFamily: F, fontWeight: 700, fontSize: 160, color: C.lime, lineHeight: 1.3}}>إلى كل المملكة</div>
      <Img src={staticFile('rex_logo_cut.png')} style={{...it(1.1), width: 900, marginTop: 150}} />
      <div style={{...it(1.4), fontFamily: F, fontWeight: 600, fontSize: 104, color: C.white, marginTop: 100, direction: 'ltr', letterSpacing: 2}}>www.sport-rex.com</div>
      <div style={{...it(1.55), fontFamily: F, fontWeight: 400, fontSize: 86, color: C.grey, marginTop: 16, direction: 'ltr'}}>@rex.sport400</div>
    </Center>
  </Full>;
};

export const V4: React.FC = () => {
  useFonts([
    {family: F, file: 'PNU-Regular.ttf', weight: '400'},
    {family: F, file: 'PNU-Bold.ttf', weight: '700'},
  ]);
  const t = useT();
  return <Full style={{fontFamily: F}}>
    <Hud t={t} />
    <Hook t={t} />
    <Callout t={t} a={8.1} b={9.9} idx="01" text="قبل الانطلاق" />
    <Callout t={t} a={10.1} b={11.9} text="تسجيل إلكتروني" />
    <Callout t={t} a={12.1} b={13.9} text="رقم موحّد لكل عدّاء" />
    <Callout t={t} a={14.1} b={15.7} text="حقيبة المشارك" />
    <Callout t={t} a={15.95} b={20.4} idx="02" text="دخول منظّم" />
    <Callout t={t} a={22.65} b={24.4} idx="03" text="إدارة سباق متكاملة" />
    <Callout t={t} a={24.6} b={27.4} text="توقيت إلكتروني بالرقاقة" sub="صناعة سعودية" />
    <Lap t={t} />
    <Callout t={t} a={31.65} b={33.9} idx="04" text="نتائج منشورة" sub="لكل مشارك" />
    <Stats t={t} />
    <LaneWipe t={t} at={8.0} />
    <LaneWipe t={t} at={15.8} />
    <LaneWipe t={t} at={22.5} />
    <LaneWipe t={t} at={31.5} />
    <EndCard t={t} />
  </Full>;
};
export const V4_END = END;
