import React from 'react';
import {Img, interpolate, staticFile} from 'remotion';
import {C, Center, Full, clamp, ease, easeIn, life, useFonts, useT} from './common';

// V2 «ما أحد يركض لحاله» — warm family story. Font: El Messiri.
const F = 'El Messiri';
const sh = '0 6px 30px rgba(0,0,0,0.55), 0 2px 6px rgba(0,0,0,0.4)';

/** elegant word-by-word rise with soft blur */
const Rise: React.FC<{t: number; a: number; b: number; y: number; size: number; color?: string; weight?: number; words: string; stagger?: number}> =
  ({t, a, b, y, size, color = C.white, weight = 600, words, stagger = 0.16}) => {
    if (t < a - 0.01 || t >= b) return null;
    const out = interpolate(t, [b - 0.4, b], [0, 1], {...clamp, easing: easeIn});
    const ws = words.split(' ');
    return <Center y={y}>
      <div style={{display: 'flex', gap: size * 0.28, direction: 'rtl', flexWrap: 'nowrap', opacity: 1 - out,
        transform: `translateY(${-out * 30}px)`}}>
        {ws.map((w, i) => {
          const p = interpolate(t, [a + i * stagger, a + i * stagger + 0.6], [0, 1], {...clamp, easing: ease});
          return <span key={i} style={{fontFamily: F, fontWeight: weight, fontSize: size, color, lineHeight: 1.25,
            textShadow: sh, opacity: p, filter: `blur(${(1 - p) * 14}px)`, transform: `translateY(${(1 - p) * 50}px)`,
            display: 'inline-block'}}>{w}</span>;
        })}
      </div>
    </Center>;
  };

/** thin lime line drawn from centre */
const Line: React.FC<{t: number; a: number; b: number; y: number; w?: number}> = ({t, a, b, y, w = 520}) => {
  const p = interpolate(t, [a, a + 0.7], [0, 1], {...clamp, easing: ease});
  const o = life(t, a, b, 0.05, 0.35);
  if (o <= 0) return null;
  return <div style={{position: 'absolute', top: y, left: 1080 - (w * p) / 2, width: w * p, height: 8, borderRadius: 4,
    background: C.lime, opacity: o, boxShadow: '0 2px 12px rgba(0,0,0,0.35)'}} />;
};

/** spoken-line subtitle in quotes */
const Quote: React.FC<{t: number; a: number; b: number; y: number; text: string}> = ({t, a, b, y, text}) => {
  const o = life(t, a, b, 0.2, 0.25);
  if (o <= 0) return null;
  const s = interpolate(t, [a, a + 0.5], [0.94, 1], {...clamp, easing: ease});
  return <Center y={y}>
    <div style={{opacity: o, transform: `scale(${s})`, display: 'flex', alignItems: 'center', gap: 26, direction: 'rtl',
      background: 'rgba(21,18,46,0.55)', padding: '20px 60px 34px', borderRadius: 30, backdropFilter: 'blur(6px)'}}>
      <span style={{fontFamily: F, fontWeight: 700, fontSize: 170, color: C.lime, lineHeight: 1}}>«</span>
      <span style={{fontFamily: F, fontWeight: 700, fontSize: 150, color: C.white, lineHeight: 1.2}}>{text}</span>
      <span style={{fontFamily: F, fontWeight: 700, fontSize: 170, color: C.lime, lineHeight: 1}}>»</span>
    </div>
  </Center>;
};

/** «بطل» — big word with golden-lime glow */
const Hero: React.FC<{t: number}> = ({t}) => {
  const a = 30.5, b = 32.4;
  const o = life(t, a, b, 0.12, 0.3);
  if (o <= 0) return null;
  const s = interpolate(t, [a, a + 1.9], [1.18, 1.0], {...clamp, easing: ease});
  return <Center y={330}>
    <div style={{fontFamily: F, fontWeight: 700, fontSize: 560, color: C.white, opacity: o, transform: `scale(${s})`,
      textShadow: `0 0 60px rgba(177,209,53,0.65), ${sh}`, lineHeight: 1}}>بطل</div>
  </Center>;
};

const EndCard: React.FC<{t: number}> = ({t}) => {
  const a = 46.3;
  if (t < a) return null;
  const bg = interpolate(t, [a, a + 0.7], [0, 1], {...clamp, easing: ease});
  const it = (d: number) => ({opacity: interpolate(t, [a + d, a + d + 0.6], [0, 1], clamp),
    transform: `translateY(${interpolate(t, [a + d, a + d + 0.8], [40, 0], {...clamp, easing: ease})}px)`,
    filter: `blur(${interpolate(t, [a + d, a + d + 0.6], [10, 0], clamp)}px)`});
  return <Full>
    <Full style={{opacity: bg, background: `radial-gradient(120% 80% at 50% 40%, ${C.purple} 0%, ${C.indigo} 55%, ${C.ink} 100%)`}} />
    <Center y={1150}>
      <Img src={staticFile('rex_logo_cut.png')} style={{width: 900, ...it(0.35)}} />
      <div style={{...it(0.8), fontFamily: F, fontWeight: 600, fontSize: 150, color: C.white, marginTop: 110, lineHeight: 1.3}}>تجربة الجري للعائلة كلها</div>
      <div style={{...it(1.05), fontFamily: F, fontWeight: 700, fontSize: 130, color: C.lime, lineHeight: 1.3}}>كل جمعة</div>
      <div style={{...it(1.35), marginTop: 90, fontFamily: F, fontWeight: 600, fontSize: 100, color: C.grey, direction: 'ltr', letterSpacing: 3}}>www.sport-rex.com</div>
      <div style={{...it(1.5), marginTop: 18, fontFamily: F, fontWeight: 400, fontSize: 84, color: C.grey, direction: 'ltr', opacity: 0.85}}>@rex.sport400</div>
    </Center>
  </Full>;
};

export const V2: React.FC = () => {
  useFonts([
    {family: F, file: 'el-messiri-arabic-400-normal.woff2', weight: '400'},
    {family: F, file: 'el-messiri-arabic-600-normal.woff2', weight: '600'},
    {family: F, file: 'el-messiri-arabic-700-normal.woff2', weight: '700'},
    {family: F, file: 'el-messiri-latin-400-normal.woff2', weight: '400'},
    {family: F, file: 'el-messiri-latin-700-normal.woff2', weight: '700'},
  ]);
  const t = useT();
  return <Full>
    {/* hook */}
    <Rise t={t} a={0.15} b={2.95} y={2330} size={210} words="هنا…" />
    <Rise t={t} a={0.75} b={2.95} y={2610} size={190} color={C.lime} weight={700} words="ما أحد يركض لحاله" stagger={0.14} />
    <Line t={t} a={1.3} b={2.95} y={2890} />
    <Rise t={t} a={5.8} b={9.3} y={2480} size={190} words="يد بيد…" />
    <Rise t={t} a={6.6} b={9.3} y={2760} size={190} color={C.lime} weight={700} words="للمضمار" />
    <Rise t={t} a={9.8} b={13.3} y={520} size={180} words="عائلات كاملة" />
    <Rise t={t} a={10.4} b={13.3} y={790} size={160} weight={400} words="على المضمار" />
    <Rise t={t} a={13.8} b={16.85} y={560} size={190} words="الصغير يركض…" />
    <Rise t={t} a={17.3} b={19.85} y={2450} size={190} color={C.lime} weight={700} words="…والكبير يشجّع" />
    <Rise t={t} a={22.75} b={26.3} y={2560} size={185} words="حتى آخر واحد…" />
    <Quote t={t} a={28.1} b={30.35} y={2350} text="إنت هيرو" />
    <Hero t={t} />
    <Rise t={t} a={32.75} b={34.85} y={2620} size={170} words="الكبير يشجّع الصغير…" stagger={0.12} />
    <Rise t={t} a={35.25} b={37.35} y={2700} size={170} color={C.lime} weight={700} words="…والصغير يشجّع الكبير" stagger={0.12} />
    <Rise t={t} a={40.3} b={42.85} y={300} size={190} words="كل جمعة…" />
    <Rise t={t} a={40.9} b={42.85} y={570} size={190} color={C.lime} weight={700} words="موعد عائلي" />
    <EndCard t={t} />
  </Full>;
};
