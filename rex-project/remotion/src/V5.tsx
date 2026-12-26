import React from 'react';
import {interpolate} from 'remotion';
import {C, Center, Full, clamp, ease, easeIn, toAr, useFonts, useT} from './common';

// V5 «سلاف» — emotional, no logo. Font: Aref Ruqaa, calligraphic reveal (ink wipe right→left).
const F = 'Aref Ruqaa';
const warm = '#FFF4E2';
const sh = '0 4px 26px rgba(30,15,0,0.55), 0 1px 4px rgba(0,0,0,0.4)';

/** handwritten-style reveal: soft mask sweeping in reading direction (RTL) */
const Ink: React.FC<{t: number; a: number; b: number; y: number; size: number; color?: string; children: React.ReactNode; dur?: number}> =
  ({t, a, b, y, size, color = warm, children, dur = 0.9}) => {
    if (t < a || t >= b) return null;
    const p = interpolate(t, [a, a + dur], [0, 1], {...clamp, easing: ease});
    const out = interpolate(t, [b - 0.45, b], [0, 1], {...clamp, easing: easeIn});
    // mask: visible from right edge to sweep position (RTL)
    const edge = p * 130 - 15; // percent
    const mask = `linear-gradient(to left, #000 ${edge - 12}%, transparent ${edge + 3}%)`;
    return <Center y={y}>
      <div style={{fontFamily: F, fontWeight: 700, fontSize: size, color, lineHeight: 1.35, textShadow: sh, whiteSpace: 'nowrap',
        WebkitMaskImage: mask, maskImage: mask, opacity: 1 - out, filter: `blur(${out * 8}px)`,
        transform: `translateY(${interpolate(t, [a, a + dur], [18, 0], {...clamp, easing: ease})}px)`}}>{children}</div>
    </Center>;
  };

/** spoken subtitle (smaller, lower) */
const Say: React.FC<{t: number; a: number; b: number; children: React.ReactNode}> = ({t, a, b, children}) => {
  const o = Math.min(interpolate(t, [a, a + 0.15], [0, 1], clamp), interpolate(t, [b - 0.15, b], [1, 0], clamp));
  if (o <= 0) return null;
  return <Center y={3000}>
    <div style={{opacity: o, fontFamily: F, fontWeight: 700, fontSize: 150, color: warm, textShadow: sh, lineHeight: 1.4,
      background: 'rgba(25,12,0,0.45)', padding: '6px 60px 26px', borderRadius: 28}}>{children}</div>
  </Center>;
};

const Title: React.FC<{t: number}> = ({t}) => {
  const a = 15.3;
  if (t < a) return null;
  const fade = interpolate(t, [19.25, 20], [1, 0], clamp);
  const line = interpolate(t, [a + 0.9, a + 1.8], [0, 1], {...clamp, easing: ease});
  return <Full style={{opacity: fade}}>
    <Full style={{background: 'linear-gradient(180deg, rgba(20,10,0,0.55) 0%, rgba(20,10,0,0.3) 22%, rgba(20,10,0,0) 38%)',
      opacity: interpolate(t, [a, a + 1], [0, 1], clamp)}} />
    <Ink t={t} a={a} b={21} y={230} size={340} dur={1.2}>سلاف</Ink>
    <div style={{position: 'absolute', top: 790, left: 1080 - 300 * line, width: 600 * line, height: 4, background: warm, opacity: 0.8, borderRadius: 2}} />
    <Ink t={t} a={a + 1.2} b={21} y={800} size={130}>المركز الأول</Ink>
    <Ink t={t} a={a + 1.8} b={21} y={990} size={86} color="rgba(255,244,226,0.85)">{toAr(18)} ديسمبر {toAr(2026)}</Ink>
    <Ink t={t} a={a + 2.0} b={21} y={2850} size={230} dur={1.1}>وهذي… بس البداية</Ink>
  </Full>;
};

export const V5: React.FC = () => {
  useFonts([{family: F, file: 'ArefRuqaa-Regular.ttf', weight: '400'}, {family: F, file: 'ArefRuqaa-Bold.ttf', weight: '700'}]);
  const t = useT();
  return <Full>
    <Ink t={t} a={0.0} b={1.6} y={1500} size={270} dur={0.5}>كلهم ركضوا…</Ink>
    <Ink t={t} a={1.66} b={3.2} y={1500} size={270} dur={0.55}>…عشان يوصلون</Ink>
    <Ink t={t} a={3.28} b={4.8} y={1460} size={340} dur={0.6} color={C.white}>بس سلاف…</Ink>
    <Say t={t} a={4.85} b={6.62}>وش اسمش؟</Say>
    <Say t={t} a={6.64} b={7.07}>سلاف</Say>
    <Say t={t} a={7.08} b={9.75}>سلاف؟ أخذت المركز الأول</Say>
    <Ink t={t} a={10.3} b={12.55} y={2850} size={230}>وصلت أول…</Ink>
    <Ink t={t} a={12.65} b={15.0} y={2850} size={210}>…وأبوها رفعها فوق الكل</Ink>
    <Title t={t} />
  </Full>;
};
