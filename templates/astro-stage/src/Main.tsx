import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, interpolate, spring, staticFile,
  useCurrentFrame, useCurrentFrame as useRealFrame, Easing} from 'remotion';
import cfg from './show.json';
import cues from './cues.json';

export const TOTAL = cfg.frames;
const FPS = 30;
const F = (s: number) => Math.round(s * FPS);
const useT = () => useCurrentFrame() / FPS;
const C = {gold: '#E7C27D', yellow: '#FFD43B'};
const GOLD = C.gold;
const FACE = cfg.face;
const CIRCLE = cfg.sections.map(z => [z.start,z.outro]);
const PUNCH = cfg.sections.map(z => [z.outro + .15,z.end - .35]);
const SIGN_G = cfg.sections.map(z => z.label);
const fontCss = [500,700,900].map(n =>
  `@font-face{font-family:Stage;font-weight:${n};src:url(${staticFile('fonts/'+n+'.ttf')});}`
).join('\n');

const AV = {cx: 225, cy: 1290, r: 130};

const bump = (t: number, a: number, b: number, ramp: number) => {
  const up = interpolate(t, [a - ramp, a], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  const dn = interpolate(t, [b, b + ramp], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  return Math.min(up, dn);
};
const circleP = (t: number) => Math.max(0, ...CIRCLE.map(([a, b]) => bump(t, a, b, 0.4)));
const punchP = (t: number) => Math.max(0, ...PUNCH.map(([a, b]) => bump(t, a + 0.12, b, 0.12)));

const Host: React.FC<{t: number}> = ({t}) => {
  const p = circleP(t);
  const z = 1 + 0.14 * punchP(t) * (1 - p);
  // 容器矩形插值
  const R = AV.r;
  const L = interpolate(p, [0, 1], [0, AV.cx - R]);
  const T = interpolate(p, [0, 1], [0, AV.cy - R]);
  const W = interpolate(p, [0, 1], [1080, 2 * R]);
  const H = interpolate(p, [0, 1], [1920, 2 * R]);
  const s1 = (2 * R) / FACE.d;
  const s = interpolate(p, [0, 1], [z, s1]);
  // 全屏态：围绕人脸放大；圆态：人脸居中
  const ox0 = FACE.x - FACE.x * z, oy0 = FACE.y - FACE.y * z;
  const ox1 = R - FACE.x * s1, oy1 = R - FACE.y * s1;
  const ox = interpolate(p, [0, 1], [ox0, ox1]);
  const oy = interpolate(p, [0, 1], [oy0, oy1]);
  return (
    <div style={{
      position: 'absolute', left: L, top: T, width: W, height: H, overflow: 'hidden',
      borderRadius: interpolate(p, [0, 0.6, 1], [0, 120, R]),
      boxShadow: p > 0.05 ? `0 0 0 ${8 * p}px ${C.gold}, 0 18px 40px rgba(0,0,0,${0.25 * p})` : 'none',
      zIndex: p > 0.5 ? 12 : 5,
    }}>
      <OffthreadVideo src={staticFile('talk_cut.mp4')} style={{
        position: 'absolute', left: 0, top: 0, width: 1080, height: 1920,
        transformOrigin: '0 0', transform: `translate(${ox}px,${oy}px) scale(${s})`,
      }} />
    </div>
  );
};

const EASE = Easing.bezier(0.22, 1, 0.36, 1);
const prog = (t: number, at: number, dur: number) => interpolate(t, [at, at + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: EASE});
const Sheen: React.FC<{at: number}> = ({at}) => {
  const t = useT();
  const p = interpolate(t, [at, at + 0.9], [-0.4, 1.4], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (t < at || t > at + 1) return null;
  return <div style={{position: 'absolute', inset: 0, background: `linear-gradient(105deg, transparent ${p * 100 - 18}%, rgba(255,255,255,.55) ${p * 100}%, transparent ${p * 100 + 18}%)`, pointerEvents: 'none'}} />;
};
const NSTARS = Array.from({length: 140}, (_, i) => {
  const r = (n: number) => { const v = Math.sin(i * 91.7 + n * 47.3) * 43758.5453; return v - Math.floor(v); };
  return {x: r(1) * 1080, y: r(2) * 1920, s: 1 + r(3) * 2.6, ph: r(4) * 6.28, sp: 0.5 + r(5), layer: r(6) < 0.33 ? 0.4 : r(6) < 0.66 ? 0.8 : 1.4};
});
const NightStage: React.FC = () => {
  const t = useRealFrame() / FPS;
  return (
    <AbsoluteFill style={{background: 'radial-gradient(120% 80% at 50% 30%, #2B2463 0%, #161A44 45%, #0B0E26 100%)'}}>
      <div style={{position: 'absolute', left: -200, top: 300, width: 900, height: 700, borderRadius: '50%', background: 'radial-gradient(circle, rgba(170,120,255,.22), transparent 65%)', transform: `translate(${Math.sin(t * 0.15) * 30}px, 0)`}} />
      <div style={{position: 'absolute', left: 450, top: 900, width: 800, height: 700, borderRadius: '50%', background: 'radial-gradient(circle, rgba(231,194,125,.14), transparent 65%)'}} />
      {NSTARS.map((s, i) => (
        <div key={i} style={{position: 'absolute', left: (s.x + t * 6 * s.layer) % 1080, top: s.y, width: s.s, height: s.s, borderRadius: '50%', background: '#fff', opacity: 0.25 + 0.6 * Math.abs(Math.sin(t * s.sp + s.ph)), boxShadow: s.s > 2.6 ? '0 0 6px #fff' : 'none'}} />
      ))}
    </AbsoluteFill>
  );
};
const SignBar: React.FC<{cur: number; from: number}> = ({cur, from}) => {
  const t = useT();
  if (t < from) return null;
  const p = prog(t, from, 0.5);
  return (
    <div style={{position: 'absolute', top: 150, left: 0, right: 0, display: 'flex', justifyContent: 'center', gap: 10, opacity: p, zIndex: 15}}>
      {SIGN_G.map((g, i) => (
        <div key={i} style={{width: 62, height: 62, borderRadius: 31, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 25, fontWeight: 700, whiteSpace: 'nowrap', fontFamily: 'Stage, sans-serif',
          background: i === cur ? GOLD : 'rgba(255,255,255,.08)', color: i === cur ? '#1D2B4F' : 'rgba(255,255,255,.55)', border: i === cur ? 'none' : '1.5px solid rgba(231,194,125,.35)',
          transform: `scale(${i === cur ? 1.12 : 1})`}}>{g}</div>
      ))}
    </div>
  );
};
const Sparkle: React.FC<{size: number}> = ({size}) => (
  <svg width={size} height={size} viewBox="0 0 20 20"><path d="M10 0 L11.6 8.4 L20 10 L11.6 11.6 L10 20 L8.4 11.6 L0 10 L8.4 8.4 Z" fill="#D4B271" /></svg>
);
// ---------- 老师介绍贴片（方案 A 定稿）：与圆形头像等高，开场第一次缩成头像时从头像旁弹出 ----------
const BRANDS: [string, string][] = [['📚', '星图深处研究院'], ['💎', '心礦疗愈珠宝'], ['🔮', '愈策 APP']];
const Emo: React.FC<{c: string}> = ({c}) => <span style={{fontFamily: 'Apple Color Emoji', marginRight: 8}}>{c}</span>;
const TeacherCard: React.FC = () => {
  const fr = useCurrentFrame();
  const t = fr / FPS;
  const a = CIRCLE[0][0] + 0.6, b = a + 4.8;
  if (t < a || t > b + 0.7) return null;
  const grow = spring({frame: fr - F(a), fps: FPS, config: {damping: 18, stiffness: 120, mass: 0.9}});
  const shrink = interpolate(t, [b, b + 0.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic)});
  const k = grow * (1 - shrink);
  const item = (i: number) => {
    const p = prog(t, a + 0.35 + i * 0.16, 0.5);
    return {opacity: p, transform: `translateY(${14 * (1 - p)}px)`} as React.CSSProperties;
  };
  const gold = '#E7C27D';
  const H = 2 * AV.r;                      // 与圆形头像等高
  const top = AV.cy - AV.r;
  const chip = (i: number, e: string, n: string) => (
    <span key={n} style={{...item(i), fontSize: 25, fontWeight: 700, color: '#fff', background: 'rgba(255,255,255,.10)', border: `1.5px solid ${gold}`, borderRadius: 999, padding: '4px 14px', whiteSpace: 'nowrap'}}><Emo c={e} />{n}</span>
  );
  return (
    <div style={{position: 'absolute', left: 372, top, width: 586, height: H, zIndex: 13, transformOrigin: '0% 50%', transform: `scale(${0.6 + 0.4 * k}, ${0.85 + 0.15 * k})`, opacity: Math.min(1, k * 1.6)}}>
      <div style={{position: 'absolute', inset: 0, borderRadius: 30, overflow: 'hidden', background: 'linear-gradient(155deg, #45247A 0%, #2A1452 60%, #1C0D3A 100%)', border: '1.5px solid rgba(255,255,255,.14)', boxShadow: '0 18px 44px rgba(40,15,80,.35)'}}>
        {[[520, 26, 8], [545, 120, 6], [470, 200, 6], [360, 30, 5]].map(([x, y, sz], i) => (
          <div key={i} style={{position: 'absolute', left: x, top: y, opacity: 0.35 + 0.4 * Math.abs(Math.sin(t * 1.3 + i))}}><Sparkle size={sz * 2} /></div>
        ))}
        <div style={{position: 'absolute', left: 30, right: 26, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 10}}>
          <div style={{...item(0), display: 'flex', alignItems: 'baseline', gap: 18, whiteSpace: 'nowrap'}}>
            <span style={{fontSize: 50, fontWeight: 900, color: '#fff', letterSpacing: 4, lineHeight: 1.1}}>陈安逸</span>
            <span style={{fontSize: 29, fontWeight: 700, color: '#fff'}}>中美双硕 · 大学老师</span>
          </div>
          <div style={{...item(1), fontSize: 31, fontWeight: 700, color: '#D9CCF2', whiteSpace: 'nowrap'}}><span style={{color: gold, fontWeight: 900}}>百万</span>学员 · <span style={{color: gold, fontWeight: 900}}>亿级</span>营收</div>
          <div style={{display: 'flex', flexWrap: 'wrap', gap: 10, marginTop: 2}}>
            {BRANDS.map(([e, n], i) => chip(2 + i, e, n))}
          </div>
        </div>
        <Sheen at={a + 1.4} />
      </div>
    </div>
  );
};
const Captions: React.FC = () => {
  const fr = useRealFrame();
  const t = fr / FPS;
  const tOld = t;
  let idx = -1;
  for (let i = 0; i < cues.length; i++) {
    if (t >= cues[i].s && t < cues[i].e) idx = i;
  }
  if (idx < 0) return null;
  const c = cues[idx];
  const v = spring({frame: fr - F(c.s - 0.05), fps: FPS, config: {damping: 16, stiffness: 260}});
  const parts = c.t.split(/(\{[^}]+\})/).filter(Boolean);
  const p = circleP(tOld);
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: interpolate(p, [0, 1], [1440, 1450]), display: 'flex', justifyContent: 'center', zIndex: 18}}>
      <div style={{fontSize: 88, whiteSpace: 'nowrap', fontWeight: 900, color: '#fff', textAlign: 'center', lineHeight: 1.25,
        WebkitTextStroke: '12px #1D2B4F', paintOrder: 'stroke fill', transform: `scale(${0.88 + 0.12 * v})`, letterSpacing: 1}}>
        {parts.map((x, i) => x.startsWith('{')
          ? <span key={i} style={{color: C.yellow}}>{x.slice(1, -1)}</span>
          : <span key={i}>{x}</span>)}
      </div>
    </div>
  );
};

export const Main: React.FC = () => {
  const t = useT();
  const i = cfg.sections.findIndex(z => z.start <= t && t < z.end);
  const scene = cfg.sections[i];
  return <AbsoluteFill style={{fontFamily:'Stage, sans-serif', color:'#fff'}}>
    <style>{fontCss}</style>
    <NightStage/>
    <Host t={t}/>
    {t < cfg.sections[0].start && <div style={{position:'absolute', top:360, width:'100%',
      textAlign:'center', fontSize:80, fontWeight:900, zIndex:10, textShadow:'0 4px 18px #0B0E26'}}>{cfg.title}</div>}
    {i >= 0 && <SignBar cur={i} from={cfg.sections[0].start}/>}
    {scene && t < scene.outro && <div style={{position:'absolute', inset:'300px 80px auto',
        display:'grid', justifyItems:'center', gap:30, opacity:prog(t,scene.start,.4)}}>
      <div style={{color:GOLD, fontWeight:900, fontSize:86}}>{scene.title}</div>
      {scene.art && <Img src={staticFile(scene.art)} style={{width:820,height:670,objectFit:'contain'}}/>}
    </div>}
    {scene && t >= scene.outro && <div style={{position:'absolute', top:268, left:80, right:80,
        zIndex:11, padding:'24px 36px', display:'flex', alignItems:'center',gap:46, fontSize:42,
        borderTop:'3px solid #E7C27D', borderRadius:28, background:'rgba(13,28,63,.92)'}}>
      <strong style={{color:GOLD,fontSize:52}}>{scene.summary}</strong>
      <div>{scene.do && <div>宜　{scene.do}</div>}{scene.avoid && <div>忌　{scene.avoid}</div>}</div>
    </div>}
    {cfg.presenter === 'chen-anyi' && <TeacherCard/>}
    <Captions/>
  </AbsoluteFill>;
};
