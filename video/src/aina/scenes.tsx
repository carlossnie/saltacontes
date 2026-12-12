import {AbsoluteFill, interpolate, random, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, easeInOut, pop, prog} from '../teaser/anim';
import {FakeQR, Play} from '../teaser/ui/bits';
import {COPY} from './copy';
import {TL} from './timeline';
import {A, ROBOTO} from './theme';
import {BlackBox, NumberPanel, PinkBars, Pointer, Reveal, SectionHeader} from './ui';

const S = TL.scenes;
const X = 156; // text column, aligned with the header title
const RX = 620; // right content column (next to the grey panel)

const typed = (text: string, f: number, a: number, b: number) => {
  const n = Math.round(text.length * interpolate(f, [a, b], [0, 1], CLAMP));
  return (
    <>
      {text.slice(0, n)}
      <span style={{opacity: 0}}>{text.slice(n)}</span>
    </>
  );
};

// ─── 1. One number ───────────────────────────────────────────────────────────
export const Xifra = () => {
  const f = useCurrentFrame();
  const m = S.xifra.marks;
  const t = interpolate(f, [m.countStart, m.countEnd], [0, 1], CLAMP);
  const value = Math.round(m.countTo * (1 - Math.pow(1 - t, 3)));
  return (
    <AbsoluteFill style={{background: A.white}}>
      <PinkBars x={1300} y={0} at={0} heights={[430, 560, 400, 330]} w={110} gap={50} />
      <Reveal at={m.pre} style={{position: 'absolute', left: X, top: 200}}>
        <span style={{fontFamily: ROBOTO, fontWeight: 300, fontSize: 64, color: A.text}}>{COPY.xifra.pre}</span>
      </Reveal>
      <div style={{position: 'absolute', left: X - 14, top: 250, fontFamily: ROBOTO, fontWeight: 900, fontSize: 420, lineHeight: 1, color: A.red, letterSpacing: '-0.02em', opacity: prog(f, m.countStart - 6, 8), fontVariantNumeric: 'tabular-nums'}}>
        {value}
        <span style={{fontSize: 260, marginLeft: 24}}>%</span>
      </div>
      <Reveal at={m.line} style={{position: 'absolute', left: X, top: 700, width: 1300}}>
        <span style={{fontFamily: ROBOTO, fontWeight: 400, fontSize: 58, lineHeight: 1.2, color: A.text}}>{COPY.xifra.line}</span>
      </Reveal>
      <div style={{position: 'absolute', left: X, bottom: 70, fontFamily: ROBOTO, fontSize: 26, color: A.mute, opacity: prog(f, m.source, 12)}}>{COPY.xifra.source}</div>
    </AbsoluteFill>
  );
};

// ─── 2. Why ──────────────────────────────────────────────────────────────────
export const Perque = () => {
  const f = useCurrentFrame();
  const m = S.perque.marks;
  const at = [m.l1, m.l2, m.l3];
  return (
    <AbsoluteFill style={{background: A.white}}>
      {COPY.perque.map((line, i) => {
        const last = i === 2;
        const dim = i < 2 ? prog(f, at[i + 1], 10) : 0;
        return (
          <Reveal key={i} at={at[i]} style={{position: 'absolute', left: X, top: 300 + i * 150}}>
            <span style={{fontFamily: ROBOTO, fontWeight: last ? 900 : 500, fontSize: last ? 104 : 84, color: last ? A.red : `rgba(17,17,17,${1 - 0.6 * dim})`}}>{line}</span>
          </Reveal>
        );
      })}
    </AbsoluteFill>
  );
};

// ─── 3. The turn, then the name ──────────────────────────────────────────────
export const Gir = () => {
  const f = useCurrentFrame();
  const m = S.gir.marks;
  const G = COPY.gir;
  const showTitle = f >= m.title - 6;
  return (
    <AbsoluteFill style={{background: A.white}}>
      {!showTitle ? (
        <div style={{position: 'absolute', left: X, top: 340, width: 1500}}>
          <Reveal at={m.q}>
            <span style={{fontFamily: ROBOTO, fontWeight: 500, fontSize: 96, lineHeight: 1.1, color: A.text}}>{G.q.split(' ').slice(0, 5).join(' ')}</span>
          </Reveal>
          <Reveal at={m.q + 8}>
            <span style={{fontFamily: ROBOTO, fontWeight: 900, fontSize: 96, lineHeight: 1.1, color: A.red}}>{G.q.split(' ').slice(5).join(' ')}</span>
          </Reveal>
        </div>
      ) : (
        <>
          <PinkBars x={1580} y={0} at={m.title} heights={[520, 690, 480]} w={96} gap={44} />
          <Reveal at={m.title} style={{position: 'absolute', left: X - 8, top: 250}}>
            <span style={{fontFamily: ROBOTO, fontWeight: 900, fontSize: 210, letterSpacing: '-0.02em', color: A.black}}>
              {G.name}
              <span style={{color: A.red}}>{G.nameEnd}</span>
            </span>
          </Reveal>
          <Reveal at={m.sub} style={{position: 'absolute', left: X, top: 500}}>
            <span style={{fontFamily: ROBOTO, fontWeight: 300, fontSize: 120, color: A.black}}>{G.sub}</span>
          </Reveal>
          <Reveal at={m.tag} style={{position: 'absolute', left: X, top: 730, width: 1200}}>
            <span style={{fontFamily: ROBOTO, fontWeight: 500, fontSize: 48, lineHeight: 1.2, color: A.red}}>{G.tag}</span>
          </Reveal>
        </>
      )}
    </AbsoluteFill>
  );
};

// ─── 4. Trobar ───────────────────────────────────────────────────────────────
const CELLS = (() => {
  const out: {q: number; r: number; d: number}[] = [];
  for (let q = -3; q <= 3; q++)
    for (let r = -3; r <= 3; r++) {
      const d = Math.max(Math.abs(q), Math.abs(r), Math.abs(-q - r));
      if (d > 3 || (d === 3 && random(`e${q}${r}`) < 0.4)) continue;
      out.push({q, r, d});
    }
  return out;
})();
const TARGET = {q: 1, r: -1};

export const Trobar = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const m = S.trobar.marks;
  const T = COPY.trobar;
  const size = 44;
  const hx = (q: number, r: number) => [size * Math.sqrt(3) * (q + r / 2), size * 1.5 * r];
  const hit = prog(f, m.hit, 8);
  const ring = ((f - m.hit) % 36) / 36;
  const [tx, ty] = hx(TARGET.q, TARGET.r);
  return (
    <AbsoluteFill style={{background: A.white}}>
      <SectionHeader title={COPY.header} />
      <NumberPanel n={1} title={T.title} body={T.body} at={m.panel} />
      <BlackBox style={{left: RX, top: 250, width: 1180, padding: '30px 40px', boxSizing: 'border-box', opacity: prog(f, m.ask - 4, 10)}}>
        <div style={{fontSize: 42, lineHeight: 1.3, fontWeight: 400}}>«{typed(T.ask, f, m.ask, m.askEnd)}»</div>
      </BlackBox>
      <svg width={640} height={560} style={{position: 'absolute', left: RX, top: 430}}>
        <g transform="translate(320 280)">
          {CELLS.map(({q, r, d}) => {
            const [x, y] = hx(q, r);
            const p = pop(f, fps, m.map + d * 4, {damping: 14});
            const isT = q === TARGET.q && r === TARGET.r;
            const pts = new Array(6)
              .fill(0)
              .map((_, k) => {
                const a = (Math.PI / 180) * (60 * k - 30);
                return `${x + (size - 3) * Math.cos(a)},${y + (size - 3) * Math.sin(a)}`;
              })
              .join(' ');
            return <polygon key={`${q},${r}`} points={pts} fill={isT && hit > 0 ? A.red : A.grey} opacity={Math.min(1, p)} transform={`translate(${x} ${y}) scale(${p}) translate(${-x} ${-y})`} />;
          })}
          {f > m.hit ? <circle cx={tx} cy={ty} r={size * (0.9 + ring)} fill="none" stroke={A.red} strokeWidth={3} opacity={1 - ring} /> : null}
        </g>
      </svg>
      <div style={{position: 'absolute', left: RX + 320 + tx + 40, top: 430 + 280 + ty, width: 350 * prog(f, m.label - 4, 12), height: 3, background: A.red}} />
      <div style={{position: 'absolute', left: RX + 720, top: 430 + 280 + ty - 50}}>
        <Reveal at={m.label}>
          <span style={{fontFamily: ROBOTO, fontWeight: 900, fontSize: 64, color: A.red}}>{T.label}</span>
        </Reveal>
        <Reveal at={m.label + 6}>
          <span style={{fontFamily: ROBOTO, fontSize: 34, color: A.text}}>{T.labelNote}</span>
        </Reveal>
      </div>
      <div style={{position: 'absolute', right: 100, bottom: 70, fontFamily: ROBOTO, fontSize: 24, color: A.mute, opacity: prog(f, m.map, 10)}}>{T.note}</div>
    </AbsoluteFill>
  );
};

// ─── 5. Arribar ──────────────────────────────────────────────────────────────
export const Arribar = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const m = S.arribar.marks;
  const R = COPY.arribar;
  const idx = m.langs.filter((t) => f >= t).length;
  const poster = pop(f, fps, m.poster, {damping: 16, stiffness: 140});
  const swap = Math.max(...m.langs.map((t) => (f >= t - 8 && f < t + 10 ? 1 - Math.abs(f - t) / 10 : 0)), 0);
  const lang = R.poster[idx];
  const audio = prog(f, m.audio, 10);
  return (
    <AbsoluteFill style={{background: A.white}}>
      <SectionHeader title={COPY.header} enter={false} />
      <NumberPanel n={2} title={R.title} body={R.body} at={m.panel} enter={false} />
      <div style={{position: 'absolute', left: 820, top: 200, width: 600, height: 790, background: A.white, border: `2px solid ${A.grey}`, boxShadow: '0 24px 60px rgba(0,0,0,0.12)', transform: `translateY(${(1 - poster) * 120}px) rotate(${(1 - poster) * -4}deg)`, opacity: Math.min(1, poster)}}>
        <div style={{height: 22, background: A.red}} />
        <div style={{position: 'absolute', left: 48, top: 70, background: A.red, color: A.white, fontFamily: ROBOTO, fontWeight: 700, fontSize: 30, padding: '6px 18px', borderRadius: 999}}>{lang.code}</div>
        <div style={{position: 'absolute', left: 48, right: 48, top: 150, opacity: 1 - swap, transform: `translateY(${swap * 30}px)`}}>
          <div style={{fontFamily: ROBOTO, fontWeight: 900, fontSize: 76, lineHeight: 1.05, color: A.black}}>{lang.text}</div>
          <div style={{marginTop: 30, fontFamily: ROBOTO, fontSize: 36, lineHeight: 1.25, color: A.text}}>{lang.sub}</div>
        </div>
        <div style={{position: 'absolute', left: 48, bottom: 48, transform: `scale(${pop(f, fps, m.qr)})`, transformOrigin: 'bottom left'}}>
          <FakeQR size={190} seed="poster" color={A.black} />
        </div>
        <div style={{position: 'absolute', right: 48, bottom: 56, display: 'flex', alignItems: 'center', gap: 12, background: A.black, color: A.white, borderRadius: 999, padding: '14px 26px', fontFamily: ROBOTO, fontWeight: 500, fontSize: 30, opacity: audio}}>
          <Play size={22} color={A.white} />
          {R.listen}
        </div>
      </div>
      <div style={{position: 'absolute', left: 1500, top: 330, display: 'flex', flexDirection: 'column', gap: 26}}>
        {R.poster.map((p, i) => {
          const on = i === idx;
          return (
            <div key={p.code} style={{width: 140, height: 84, borderRadius: 999, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: ROBOTO, fontWeight: 700, fontSize: 36, background: on ? A.red : A.white, color: on ? A.white : A.mute, border: `3px solid ${on ? A.red : A.grey}`, opacity: prog(f, m.poster + 10 + i * 5, 10)}}>
              {p.code}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ─── 6. Acompanyar ───────────────────────────────────────────────────────────
const Bubble = ({who, mine, children, at, top}: {who: string; mine?: boolean; children: React.ReactNode; at: number; top: number}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = pop(f, fps, at, {damping: 15, stiffness: 180});
  return (
    <div style={{position: 'absolute', top, left: mine ? undefined : RX, right: mine ? 100 : undefined, maxWidth: 900, opacity: Math.min(1, p), transform: `translateY(${(1 - p) * 24}px)`, textAlign: mine ? 'right' : 'left'}}>
      <div style={{fontFamily: ROBOTO, fontSize: 24, color: A.mute, marginBottom: 8}}>{who}</div>
      <div style={{display: 'inline-block', textAlign: 'left', padding: '22px 32px', borderRadius: 30, fontFamily: ROBOTO, fontSize: 40, lineHeight: 1.25, background: mine ? A.black : '#EFEFEF', color: mine ? A.white : A.text, borderTopLeftRadius: mine ? 30 : 6, borderTopRightRadius: mine ? 6 : 30}}>{children}</div>
    </div>
  );
};

export const Acompanyar = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const m = S.acompanyar.marks;
  const P = COPY.acompanyar;
  const aOut = interpolate(f, [m.form - 12, m.form], [1, 0], {...CLAMP, easing: easeInOut});
  const bIn = prog(f, m.form - 2, 16);
  const pulse = f > m.button ? ((f - m.button) % 36) / 36 : 0;
  const cur = interpolate(f, [m.button + 2, m.button + 30], [0, 1], {...CLAMP, easing: easeInOut});
  const bx = 1290;
  const by = 760;
  return (
    <AbsoluteFill style={{background: A.white}}>
      <SectionHeader title={COPY.header} enter={false} />
      <NumberPanel n={3} title={P.title} body={P.body} at={m.panel} enter={false} />
      <div style={{position: 'absolute', inset: 0, opacity: aOut}}>
        <Bubble who="Laia" at={m.said} top={230}>
          {typed(P.said, f, m.said + 4, m.saidEnd)}
        </Bubble>
        <Bubble who="Acompanya'm" mine at={m.ask} top={400}>
          {P.ask}
        </Bubble>
        <Bubble who="Laia" at={m.answer} top={570}>
          {P.answer}
        </Bubble>
        <div style={{position: 'absolute', left: RX, top: 790, width: 1180, borderLeft: `14px solid ${A.red}`, background: A.white, boxShadow: '0 16px 40px rgba(0,0,0,0.10)', padding: '26px 34px', boxSizing: 'border-box', opacity: prog(f, m.result, 12), transform: `translateX(${(1 - prog(f, m.result, 16)) * 40}px)`}}>
          <div style={{fontFamily: ROBOTO, fontWeight: 700, fontSize: 44, color: A.black}}>{P.result}</div>
          <div style={{fontFamily: ROBOTO, fontSize: 28, color: A.mute, marginTop: 8}}>{P.resultSource}</div>
        </div>
      </div>
      <div style={{position: 'absolute', inset: 0, opacity: bIn, transform: `translateY(${(1 - bIn) * 40}px)`}}>
        <div style={{position: 'absolute', left: RX, top: 230, width: 1180, height: 640, border: `2px solid ${A.grey}`, background: A.white}}>
          <div style={{height: 18, background: A.grey}} />
          <div style={{position: 'absolute', left: 48, top: 56, fontFamily: ROBOTO, fontWeight: 500, fontSize: 44, color: A.black}}>{P.formTitle}</div>
          {P.fields.map(([label, value], i) => {
            const fill = prog(f, m.fields[i], 8);
            return (
              <div key={label} style={{position: 'absolute', left: 48, top: 150 + i * 120, width: 560}}>
                <div style={{fontFamily: ROBOTO, fontSize: 24, color: A.mute}}>{label}</div>
                <div style={{marginTop: 8, height: 60, background: '#F3F3F3', borderBottom: `3px solid ${fill > 0 ? A.black : A.grey}`, display: 'flex', alignItems: 'center', padding: '0 20px', fontFamily: ROBOTO, fontSize: 32, color: A.text}}>{typed(value, f, m.fields[i], m.fields[i] + 6)}</div>
              </div>
            );
          })}
        </div>
        <div style={{position: 'absolute', left: bx - 14, top: by - 14, width: 378, height: 108, borderRadius: 18, border: `4px solid ${A.black}`, opacity: f > m.button ? 1 - pulse : 0, transform: `scale(${1 + 0.12 * pulse})`}} />
        <div style={{position: 'absolute', left: bx, top: by, width: 350, height: 80, borderRadius: 12, background: A.red, color: A.white, fontFamily: ROBOTO, fontWeight: 700, fontSize: 32, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{P.button}</div>
        <div style={{position: 'absolute', left: interpolate(cur, [0, 1], [1820, bx + 250]), top: interpolate(cur, [0, 1], [1040, by + 46]), opacity: prog(f, m.button + 2, 6)}}>
          <Pointer />
        </div>
        <Reveal at={m.last} style={{position: 'absolute', left: RX, top: 900}}>
          <span style={{fontFamily: ROBOTO, fontWeight: 900, fontSize: 72, color: A.red}}>{P.last}</span>
        </Reveal>
      </div>
      <div style={{position: 'absolute', right: 100, bottom: 40, fontFamily: ROBOTO, fontSize: 24, color: A.mute}}>{P.note}</div>
    </AbsoluteFill>
  );
};

// ─── 7. Made with Aina ───────────────────────────────────────────────────────
export const Aina = () => {
  const f = useCurrentFrame();
  const m = S.aina.marks;
  const K = COPY.aina;
  const box = prog(f, m.box, 14);
  return (
    <AbsoluteFill style={{background: A.white}}>
      <SectionHeader title={K.head} at={m.head} />
      <BlackBox style={{left: X, top: 230, width: 1608, height: 480, padding: '40px 60px', boxSizing: 'border-box', opacity: box, transform: `translateY(${(1 - box) * 30}px)`}}>
        <div style={{fontSize: 44, fontWeight: 500, textTransform: 'uppercase'}}>{K.box}</div>
        <div style={{marginTop: 36, display: 'grid', gridTemplateColumns: '1fr', rowGap: 14}}>
          {K.items.map(([name, role], i) => (
            <div key={name} style={{fontSize: 38, lineHeight: 1.2, opacity: prog(f, m.items[i], 8), transform: `translateX(${(1 - prog(f, m.items[i], 12)) * -20}px)`}}>
              • {name} <span style={{color: '#FF8E8C'}}>({role})</span>
            </div>
          ))}
        </div>
      </BlackBox>
      <Reveal at={m.line} style={{position: 'absolute', left: X, top: 790}}>
        <span style={{fontFamily: ROBOTO, fontWeight: 500, fontSize: 56, color: A.text}}>
          {K.line.split('. ')[0]}. <span style={{color: A.red, fontWeight: 900}}>{K.line.split('. ')[1]}</span>
        </span>
      </Reveal>
    </AbsoluteFill>
  );
};

// ─── 8. Promise ──────────────────────────────────────────────────────────────
export const Final = () => {
  const f = useCurrentFrame();
  const m = S.final.marks;
  const K = COPY.final;
  const fade = interpolate(f, [m.fadeOut, S.final.dur], [1, 0], CLAMP);
  const box = prog(f, m.box, 14);
  return (
    <AbsoluteFill style={{background: A.white}}>
      <AbsoluteFill style={{opacity: fade}}>
        <PinkBars x={1520} y={0} at={m.bars} heights={[480, 650, 520, 430]} w={84} gap={38} />
        <Reveal at={m.title} style={{position: 'absolute', left: X - 8, top: 170}}>
          <span style={{fontFamily: ROBOTO, fontWeight: 900, fontSize: 200, letterSpacing: '-0.02em', color: A.black}}>
            {K.name}
            <span style={{color: A.red}}>{K.nameEnd}</span>
          </span>
        </Reveal>
        <Reveal at={m.sub} style={{position: 'absolute', left: X, top: 410}}>
          <span style={{fontFamily: ROBOTO, fontWeight: 300, fontSize: 112, color: A.black}}>{K.sub}</span>
        </Reveal>
        <Reveal at={m.motto} style={{position: 'absolute', left: X, top: 620}}>
          <span style={{fontFamily: ROBOTO, fontWeight: 700, fontSize: 76, color: A.red}}>{K.motto}</span>
        </Reveal>
        <div style={{position: 'absolute', right: 0, top: 760, width: 760 * box, height: 200, background: A.black, overflow: 'hidden'}}>
          <div style={{position: 'absolute', left: 80, top: 46, width: 640, fontFamily: ROBOTO, color: A.white, opacity: prog(f, m.box + 8, 10)}}>
            <div style={{fontSize: 40, fontWeight: 500}}>{K.box1}</div>
            <div style={{fontSize: 36, marginTop: 10}}>{K.box2}</div>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
