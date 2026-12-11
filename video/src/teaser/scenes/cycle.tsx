import {AbsoluteFill, interpolate, interpolateColors, random, useCurrentFrame, useVideoConfig} from 'remotion';
import {CLAMP, easeInOut, exit, pop, prog, rise} from '../anim';
import {COPY} from '../copy';
import {Check, Cursor, FakeQR, Mic, Play, SourceChip, Typed, Waveform} from '../ui/bits';
import {hexA} from '../ui/dots';
import {Card, Headline, ModelChips, Tag} from '../ui/layers';
import {TL} from '../timeline';
import {C, F} from '../theme';

const PX = 900; // right panel left edge
const PW = 900; // right panel width

/** Voice bubble: mic, live bars while speaking, transcript typed in. */
const VoiceBubble = ({at, endTyping, text, top, left = 40, width = PW - 80}: {at: number; endTyping: number; text: string; top: number; left?: number; width?: number}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = pop(f, fps, at);
  const typing = interpolate(f, [at + 6, endTyping], [0, 1], CLAMP);
  const active = interpolate(f, [at, at + 6, endTyping - 4, endTyping + 6], [0, 1, 1, 0.15], CLAMP);
  return (
    <div style={{position: 'absolute', left, top, width, display: 'flex', gap: 22, alignItems: 'flex-start', opacity: Math.min(1, p), transform: `translateY(${(1 - p) * 20}px)`}}>
      <div style={{flex: 'none', width: 64, height: 64, borderRadius: 32, background: hexA(C.mint, 0.16), border: `2px solid ${C.mint}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <Mic size={30} color={C.mint} />
      </div>
      <div style={{flex: 1}}>
        <Waveform bars={34} height={40} active={active} seed={text.slice(0, 6)} />
        <div style={{marginTop: 12, fontFamily: F.sans, fontSize: 31, lineHeight: 1.35, color: C.paper}}>
          «<Typed text={text} p={typing} />»
        </div>
      </div>
    </div>
  );
};

// ─── 4. Troba ────────────────────────────────────────────────────────────────
const HEX_CELLS = (() => {
  const cells: {q: number; r: number; v: number; d: number}[] = [];
  for (let q = -3; q <= 3; q++) {
    for (let r = -3; r <= 3; r++) {
      const s = -q - r;
      const d = Math.max(Math.abs(q), Math.abs(r), Math.abs(s));
      if (d > 3) continue;
      if (d === 3 && random(`edge-${q}-${r}`) < 0.45) continue;
      cells.push({q, r, v: random(`cov-${q}-${r}`), d});
    }
  }
  return cells;
})();
const FLAGGED = [...HEX_CELLS].sort((a, b) => a.v - b.v).slice(0, 3);

export const Troba = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = TL.scenes.troba;
  const m = s.marks;
  const T = COPY.troba;
  const size = 30;
  const hx = (q: number, r: number) => [size * Math.sqrt(3) * (q + r / 2), size * 1.5 * r];
  return (
    <AbsoluteFill style={{opacity: exit(f, s.dur)}}>
      <Headline head={T.head} body={T.body} at={m.head} />
      <Card style={{left: PX, top: 180, width: PW, height: 720, ...rise(f, m.voice - 6, 16, 30)}}>
        <Tag style={{position: 'absolute', right: 32, top: 30}}>{T.tag}</Tag>
        <VoiceBubble at={m.voice} endTyping={m.map - 8} text={T.question} top={84} />
        {/* map */}
        <div style={{position: 'absolute', left: 40, top: 290, width: 420, fontFamily: F.sans, fontSize: 22, color: C.mute, ...rise(f, m.map - 4, 12, 10)}}>{T.mapTitle}</div>
        <svg width={440} height={360} style={{position: 'absolute', left: 30, top: 320}}>
          <g transform="translate(220 180)">
            {HEX_CELLS.map(({q, r, v, d}) => {
              const [x, y] = hx(q, r);
              const p = pop(f, fps, m.map + d * 4 + random(`h${q}${r}`) * 6, {damping: 13});
              const col = interpolateColors(v, [0, 0.5, 1], [C.amber, '#B9A27A', C.mint]);
              const pts = new Array(6).fill(0).map((_, k) => {
                const a = (Math.PI / 180) * (60 * k - 30);
                return `${x + (size - 2.5) * Math.cos(a)},${y + (size - 2.5) * Math.sin(a)}`;
              });
              return <polygon key={`${q},${r}`} points={pts.join(' ')} fill={col} opacity={0.88 * Math.min(1, p)} transform={`translate(${x} ${y}) scale(${p}) translate(${-x} ${-y})`} />;
            })}
            {FLAGGED.map(({q, r}, i) => {
              const [x, y] = hx(q, r);
              const p = prog(f, m.flags + i * 6, 10);
              const pulse = ((f - m.flags - i * 6) % 30) / 30;
              return (
                <g key={i} opacity={p}>
                  <circle cx={x} cy={y} r={size * (0.9 + pulse * 0.9)} fill="none" stroke={C.amber} strokeWidth={2.5} opacity={f > m.flags ? 1 - pulse : 0} />
                  <circle cx={x} cy={y} r={15} fill={C.ink} stroke={C.paper} strokeWidth={2} />
                  <text x={x} y={y + 6} textAnchor="middle" fontFamily="Inter" fontWeight={700} fontSize={17} fill={C.paper}>
                    {'ABC'[i]}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
        <div style={{position: 'absolute', left: 64, top: 676, display: 'flex', alignItems: 'center', gap: 10, fontFamily: F.sans, fontSize: 18, color: C.mute, opacity: prog(f, m.map + 20, 12)}}>
          baixa
          <div style={{width: 160, height: 10, borderRadius: 5, background: `linear-gradient(90deg, ${C.amber}, #B9A27A, ${C.mint})`}} />
          alta
        </div>
        {/* ranked list */}
        <div style={{position: 'absolute', left: 500, top: 290, width: 360}}>
          <div style={{fontFamily: F.sans, fontSize: 22, color: C.mute, ...rise(f, m.list - 4, 12, 10)}}>{T.listTitle}</div>
          {T.places.map((name, i) => {
            const p = prog(f, m.list + i * 8, 18);
            const w = [0.94, 0.76, 0.6][i];
            return (
              <div key={name} style={{marginTop: 26, ...rise(f, m.list + i * 8, 14, 14)}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 14, fontFamily: F.sans, fontSize: 28, fontWeight: 600}}>
                  <span style={{width: 34, height: 34, borderRadius: 17, border: `2px solid ${C.paper}`, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: 17, fontWeight: 700}}>{'ABC'[i]}</span>
                  {name}
                </div>
                <div style={{marginTop: 10, height: 12, borderRadius: 6, background: C.line}}>
                  <div style={{width: `${w * p * 100}%`, height: '100%', borderRadius: 6, background: C.amber}} />
                </div>
              </div>
            );
          })}
        </div>
        <SourceChip style={{position: 'absolute', left: 500, top: 660, ...rise(f, m.source, 12, 10)}}>{T.source}</SourceChip>
      </Card>
      <ModelChips models={T.models} at={m.voice + 8} />
    </AbsoluteFill>
  );
};

// ─── 5. Explica ──────────────────────────────────────────────────────────────
export const Explica = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = TL.scenes.explica;
  const m = s.marks;
  const E = COPY.explica;
  const textLen = E.sentence.reduce<number>((n, seg) => n + (typeof seg === 'string' ? seg.length : 0), 0);
  let budget = Math.round(textLen * interpolate(f, [m.type, m.typeEnd], [0, 1], CLAMP));
  let slotIdx = -1;
  const darkAmber = '#B8561A';
  return (
    <AbsoluteFill style={{opacity: exit(f, s.dur)}}>
      <Headline head={E.head} body={E.body} at={m.head} />
      <Card light style={{left: PX, top: 180, width: PW, height: 520, padding: '46px 54px', boxSizing: 'border-box', ...rise(f, m.doc, 16, 30)}}>
        <Tag color={darkAmber} style={{position: 'absolute', right: 32, top: 30}}>{E.tag}</Tag>
        <div style={{fontFamily: F.serif, fontSize: 52, color: C.ink, marginTop: 30}}>{E.docTitle}</div>
        <div style={{height: 2, background: 'rgba(11,12,15,0.12)', margin: '22px 0 26px'}} />
        <div style={{fontFamily: F.sans, fontSize: 36, lineHeight: 1.62, color: '#22252c'}}>
          {E.sentence.map((seg, i) => {
            if (typeof seg === 'string') {
              const n = Math.max(0, Math.min(seg.length, budget));
              budget -= seg.length;
              return (
                <span key={i}>
                  {seg.slice(0, n)}
                  <span style={{opacity: 0}}>{seg.slice(n)}</span>
                </span>
              );
            }
            slotIdx++;
            const reached = budget > 0 || (budget === 0 && f >= m.typeEnd);
            const fillAt = m.slots[slotIdx];
            const fill = pop(f, fps, fillAt, {damping: 12, stiffness: 220});
            const filled = f >= fillAt;
            return (
              <span
                key={i}
                style={{
                  display: 'inline-block',
                  padding: '0 12px',
                  margin: '0 2px',
                  lineHeight: 1.25,
                  borderRadius: 10,
                  border: `2.5px ${filled ? 'solid' : 'dashed'} ${filled ? '#1E9E7A' : darkAmber}`,
                  background: filled ? hexA(C.mint, 0.28) : hexA(C.amber, 0.1),
                  opacity: reached ? 1 : 0,
                  fontWeight: 650,
                  color: '#0d3b2f',
                  transform: filled ? `scale(${0.85 + 0.15 * fill})` : undefined,
                }}
              >
                <span style={{opacity: filled ? Math.min(1, fill) : 0}}>{seg.slot}</span>
              </span>
            );
          })}
        </div>
      </Card>
      {/* the data row the code reads from */}
      <Card style={{left: PX, top: 736, width: PW, height: 150, ...rise(f, m.row, 14, 20)}}>
        <div style={{position: 'absolute', left: 36, top: 26, right: 36, display: 'flex', gap: 20}}>
          {E.row.map(([k, v], i) => {
            const on = interpolate(f, [m.slots[i] - 4, m.slots[i], m.slots[i] + 20], [0, 1, 0.55], CLAMP);
            return (
              <div key={k} style={{flex: 1, borderRadius: 14, padding: '12px 18px', border: `2px solid ${on > 0 ? hexA(C.mint, 0.3 + 0.7 * on) : C.line}`, background: hexA(C.mint, 0.1 * on)}}>
                <div style={{fontFamily: F.mono, fontSize: 18, color: C.faint}}>{k}</div>
                <div style={{fontFamily: F.mono, fontSize: 28, color: on > 0 ? C.mint : C.paper, marginTop: 4}}>{v}</div>
              </div>
            );
          })}
        </div>
        <SourceChip style={{position: 'absolute', right: 40, bottom: -46, ...rise(f, m.source, 12, 8)}}>{E.rowSource}</SourceChip>
      </Card>
      <ModelChips models={E.models} at={m.doc + 10} />
    </AbsoluteFill>
  );
};

// ─── 6. Arriba ───────────────────────────────────────────────────────────────
export const Arriba = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = TL.scenes.arriba;
  const m = s.marks;
  const A = COPY.arriba;
  const fan = pop(f, fps, m.fan, {damping: 15, stiffness: 120});
  const bands = [C.mint, C.sky, C.amber];
  const cw = 300;
  const ch = 450;
  const cx = PX + PW / 2 - 20;
  const cy = 560;
  return (
    <AbsoluteFill style={{opacity: exit(f, s.dur)}}>
      <Headline head={A.head} body={A.body} at={m.head} />
      {A.cards
        .map((card, i) => ({card, i}))
        .map(({card, i}) => {
          const k = i - 1; // -1, 0, 1
          const enter = pop(f, fps, m.stack + (2 - i) * 4);
          const x = cx - cw / 2 + k * 306 * fan + (1 - fan) * k * 10;
          const y = cy - ch / 2 + Math.abs(k) * 26 * fan + (1 - enter) * 60;
          const rot = k * 6 * fan + (1 - fan) * k * 2;
          const audio = interpolate(f, [m.audio + i * 6, m.audio + i * 6 + 30], [0, 1], CLAMP);
          const qr = pop(f, fps, m.qr + i * 5);
          return (
            <div
              key={card.code}
              style={{
                position: 'absolute',
                left: x,
                top: y,
                width: cw,
                height: ch,
                borderRadius: 26,
                background: C.paper,
                overflow: 'hidden',
                transform: `rotate(${rot}deg)`,
                opacity: Math.min(1, enter),
                boxShadow: '0 30px 70px rgba(0,0,0,0.5)',
              }}
            >
              <div style={{height: 78, background: bands[i], display: 'flex', alignItems: 'center', gap: 16, padding: '0 26px'}}>
                <span style={{fontFamily: F.mono, fontWeight: 500, fontSize: 30, color: C.ink}}>{card.code}</span>
                <span style={{fontFamily: F.sans, fontWeight: 600, fontSize: 22, color: 'rgba(11,12,15,0.7)'}}>{card.label}</span>
              </div>
              <div style={{padding: '30px 28px 0', fontFamily: F.serif, fontSize: 46, lineHeight: 1.06, color: C.ink}}>{card.text}</div>
              <div style={{position: 'absolute', left: 26, bottom: 30, display: 'flex', flexDirection: 'column', gap: 12, opacity: prog(f, m.audio + i * 6, 10)}}>
                <span style={{display: 'inline-flex', alignItems: 'center', gap: 8, background: C.ink, color: C.paper, borderRadius: 999, padding: '8px 16px', fontFamily: F.sans, fontWeight: 600, fontSize: 20, width: 'fit-content'}}>
                  <Play size={16} color={C.paper} />
                  {A.listen}
                </span>
                <div style={{transform: 'scale(0.7)', transformOrigin: 'left center'}}>
                  <Waveform bars={14} height={34} active={audio * (1 - interpolate(f, [m.audio + 60, m.audio + 80], [0, 0.85], CLAMP))} color={C.ink} seed={card.code} />
                </div>
              </div>
              <div style={{position: 'absolute', right: 24, bottom: 24, transform: `scale(${qr})`, transformOrigin: 'bottom right'}}>
                <FakeQR size={104} seed={card.code} />
              </div>
            </div>
          );
        })}
      <ModelChips models={A.models} at={m.stack + 10} />
    </AbsoluteFill>
  );
};

// ─── 7. Acompanya ────────────────────────────────────────────────────────────
export const Acompanya = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = TL.scenes.acompanya;
  const m = s.marks;
  const P = COPY.acompanya;
  const phaseA = interpolate(f, [m.form - 12, m.form], [1, 0], {...CLAMP, easing: easeInOut});
  const phaseB = prog(f, m.form - 2, 16);
  const btn = pop(f, fps, m.button);
  const pulse = f > m.button ? ((f - m.button) % 36) / 36 : 0;
  const cur = interpolate(f, [m.button + 4, m.button + 30], [0, 1], {...CLAMP, easing: easeInOut});
  const bx = 560; // button position inside form card
  const by = 560;
  return (
    <AbsoluteFill style={{opacity: exit(f, s.dur)}}>
      <Headline
        head={P.head}
        body={P.body}
        at={m.head}
        extra={<div style={{marginTop: 34, fontFamily: F.serif, fontStyle: 'italic', fontSize: 50, lineHeight: 1.1, color: C.mint, ...rise(f, m.button, 16, 18)}}>{P.last}</div>}
      />
      <Card style={{left: PX, top: 170, width: PW, height: 740, overflow: 'hidden', ...rise(f, m.voice - 6, 16, 30)}}>
        <Tag style={{position: 'absolute', right: 32, top: 30, zIndex: 5}}>{P.tag}</Tag>
        {/* phase A: listen, extract facts, ask, traffic light */}
        <div style={{position: 'absolute', inset: 0, opacity: phaseA, transform: `translateY(${(1 - phaseA) * -40}px)`}}>
          <VoiceBubble at={m.voice} endTyping={m.facts[0] - 8} text={P.said} top={84} />
          <div style={{position: 'absolute', left: 126, top: 262, display: 'flex', gap: 16}}>
            {P.facts.map((fact, i) => {
              const p = pop(f, fps, m.facts[i]);
              const col = fact.sure ? C.mint : C.amber;
              const conf = fact.sure ? 0.9 + 0.06 * i : 0.5;
              return (
                <div key={fact.label} style={{borderRadius: 14, padding: '12px 16px', border: `2px solid ${col}`, background: hexA(col, 0.08), opacity: Math.min(1, p), transform: `translateY(${(1 - p) * 16}px)`}}>
                  <div style={{display: 'flex', alignItems: 'center', gap: 8, fontFamily: F.sans, fontSize: 24, fontWeight: 600}}>
                    {fact.sure ? <Check size={20} /> : <span style={{color: C.amber, fontWeight: 800}}>?</span>}
                    {fact.label}
                  </div>
                  <div style={{marginTop: 8, display: 'flex', alignItems: 'center', gap: 10}}>
                    <div style={{width: 120, height: 7, borderRadius: 4, background: C.line}}>
                      <div style={{width: `${conf * 100 * prog(f, m.facts[i] + 2, 16)}%`, height: '100%', borderRadius: 4, background: col}} />
                    </div>
                    <span style={{fontFamily: F.mono, fontSize: 16, color: col}}>{fact.sure ? P.sure : P.unsure}</span>
                  </div>
                </div>
              );
            })}
          </div>
          <div style={{position: 'absolute', right: 40, top: 392, maxWidth: 640, borderRadius: 22, borderTopRightRadius: 6, padding: '18px 24px', background: hexA(C.mint, 0.14), border: `2px solid ${C.mint}`, fontFamily: F.sans, fontSize: 30, fontWeight: 500, ...rise(f, m.ask, 14, 16)}}>
            {P.ask}
          </div>
          <div style={{position: 'absolute', left: 40, right: 40, top: 520}}>
            {P.rows.map((row, i) => {
              const col = row.state === 'green' ? C.mint : C.grey;
              return (
                <div key={row.name} style={{display: 'flex', alignItems: 'center', gap: 20, padding: '16px 0', borderTop: `1.5px solid ${C.line}`, ...rise(f, m.rows[i], 14, 14)}}>
                  <div style={{width: 30, height: 30, borderRadius: 15, background: col, boxShadow: row.state === 'green' ? `0 0 16px ${C.mint}` : 'none'}} />
                  <div style={{flex: 1}}>
                    <div style={{fontFamily: F.sans, fontSize: 28, fontWeight: 600}}>{row.name}</div>
                    <div style={{fontFamily: F.sans, fontSize: 22, color: col, marginTop: 2}}>{row.note}</div>
                  </div>
                  <SourceChip>{P.font}</SourceChip>
                </div>
              );
            })}
          </div>
        </div>
        {/* phase B: the form, the highlight, the person's own click */}
        <div style={{position: 'absolute', inset: 0, opacity: phaseB, transform: `translateY(${(1 - phaseB) * 40}px)`}}>
          <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 64, background: C.ink3, borderBottom: `1.5px solid ${C.line}`, display: 'flex', alignItems: 'center', gap: 10, padding: '0 24px'}}>
            {[0, 1, 2].map((k) => (
              <div key={k} style={{width: 13, height: 13, borderRadius: 7, background: C.faint}} />
            ))}
            <div style={{marginLeft: 18, flex: 0.62, height: 34, borderRadius: 17, background: C.ink, fontFamily: F.mono, fontSize: 17, color: C.mute, display: 'flex', alignItems: 'center', padding: '0 18px'}}>{P.url}</div>
          </div>
          <div style={{position: 'absolute', left: 54, top: 104, fontFamily: F.serif, fontSize: 44}}>{P.formTitle}</div>
          {P.fields.map(([label, value], i) => {
            const fill = prog(f, m.fields[i], 10);
            return (
              <div key={label} style={{position: 'absolute', left: 54, top: 196 + i * 104, width: 560}}>
                <div style={{fontFamily: F.sans, fontSize: 20, color: C.mute}}>{label}</div>
                <div style={{marginTop: 8, height: 54, borderRadius: 12, border: `2px solid ${fill > 0 ? hexA(C.mint, 0.4 + 0.6 * fill) : C.line}`, background: C.ink, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 18px', fontFamily: F.sans, fontSize: 26}}>
                  <Typed text={value} p={fill} caret={false} />
                  <span style={{opacity: fill}}>
                    <Check size={22} />
                  </span>
                </div>
              </div>
            );
          })}
          {/* the submit button: highlighted, never pressed by the assistant */}
          <div style={{position: 'absolute', left: bx - 10, top: by - 10, width: 300, height: 86, borderRadius: 22, border: `3px solid ${C.mint}`, opacity: f > m.button ? 1 - pulse : 0, transform: `scale(${1 + pulse * 0.16})`}} />
          <div style={{position: 'absolute', left: bx, top: by, width: 280, height: 66, borderRadius: 16, background: C.mint, color: C.ink, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F.sans, fontWeight: 700, fontSize: 26, transform: `scale(${0.96 + 0.04 * btn})`, boxShadow: `0 0 ${30 * btn}px ${hexA(C.mint, 0.5)}`}}>
            {P.button}
          </div>
          <div style={{position: 'absolute', left: bx - 300, top: by + 100, fontFamily: F.sans, fontSize: 26, fontWeight: 600, color: C.mint, ...rise(f, m.button + 8, 14, 10)}}>{P.pointer}</div>
          <div style={{position: 'absolute', left: interpolate(cur, [0, 1], [880, bx + 200]) + Math.sin(f / 9) * 3 * cur, top: interpolate(cur, [0, 1], [760, by + 40]) + Math.cos(f / 11) * 2 * cur, opacity: prog(f, m.button + 4, 6)}}>
            <Cursor />
          </div>
        </div>
      </Card>
      <ModelChips models={P.models} at={m.voice + 8} />
    </AbsoluteFill>
  );
};
