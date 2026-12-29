import React from "react";
import {AbsoluteFill, Loop, OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {CornerTag, CutFlash, FilmGrain, PaperBackdrop, StampSlam, Vignette} from "./Effects";

const FONT = "DejaVu Sans, Liberation Sans, sans-serif";
const safeFile = (f?: string) => (f ? staticFile(f) : undefined);

// 1. Opening deep-wood tactile chapter title (ONLY at chapter start!)
export const OpeningTitleScene: React.FC<{kicker: string; title: string; subtitle?: string}> = ({kicker, title, subtitle}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pop = spring({frame, fps, config: {damping: 14}});
  const barW = interpolate(frame, [2, 18], [0, 260], {extrapolateRight: "clamp"});
  return (
    <AbsoluteFill>
      <PaperBackdrop tone="wood" bgUrl={safeFile("bgs/bg_deep_wood.jpg")} />
      <AbsoluteFill style={{alignItems: "center", justifyContent: "center", fontFamily: FONT, flexDirection: "column"}}>
        <div style={{color: "#f0b44e", fontSize: 22, fontWeight: 800, letterSpacing: 5, opacity: pop}}>{kicker}</div>
        <div style={{width: barW, height: 5, background: "#dc3a2e", margin: "18px 0 22px 0"}} />
        <div style={{color: "#f8f4ec", fontSize: 64, fontWeight: 900, letterSpacing: 2, transform: `scale(${0.92 + 0.08 * pop})`, textShadow: "0 10px 30px rgba(0,0,0,0.6)", textAlign: "center", padding: "0 48px"}}>
          {title}
        </div>
        {subtitle ? <div style={{color: "#d9d2c4", fontSize: 24, marginTop: 18, opacity: interpolate(frame, [10, 24], [0, 1], {extrapolateRight: "clamp"})}}>{subtitle}</div> : null}
      </AbsoluteFill>
      <Vignette strength={0.62} />
      <FilmGrain opacity={0.07} />
    </AbsoluteFill>
  );
};

// 2. REAL moving V1 3D Studio v6 clip (holds entire first-person thought cleanly!)
export const StudioHostScene: React.FC<{label?: string}> = ({label}) => {
  const frame = useCurrentFrame();
  const zoom = interpolate(frame, [0, 240], [1.0, 1.045], {extrapolateRight: "clamp"});
  return (
    <AbsoluteFill style={{backgroundColor: "#141210"}}>
      <Loop durationInFrames={160}>
        <OffthreadVideo
          src={staticFile("studio/v1_studio_pingpong.mp4")}
          style={{width: "100%", height: "100%", objectFit: "cover", transform: `scale(${zoom})`}}
          muted
        />
      </Loop>
      {label ? <CornerTag label={label} sub="RELATEFILES STUDIO" /> : null}
      <Vignette strength={0.40} />
      <CutFlash durationFrames={5} />
    </AbsoluteFill>
  );
};

// 3. Skill 01: VOX PAPER COLLAGE (multi-layer cut-out photos, torn strip, highlighter swipe, red string!)
export const VoxCollageScene: React.FC<{
  photoA: string; photoB?: string; headline: string; highlight: string; kicker?: string; sub?: string;
}> = ({photoA, photoB, headline, highlight, kicker = "ARCHIVED CASE", sub}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p1 = spring({frame, fps, config: {damping: 13}});
  const p2 = spring({frame: frame - 8, fps, config: {damping: 14}});
  const hlProg = interpolate(frame, [14, 34], [0, 100], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const driftA = Math.sin(frame * 0.04) * 5;
  const driftB = Math.cos(frame * 0.035) * 6;
  const lineProg = interpolate(frame, [10, 28], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const parts = headline.split(highlight);
  return (
    <AbsoluteFill>
      <PaperBackdrop tone="news" bgUrl={safeFile("bgs/bg_newsprint.jpg")} />
      {/* Animated red yarn connecting collage photos */}
      {photoB ? (
        <svg style={{position: "absolute", inset: 0, width: "100%", height: "100%", zIndex: 2}}>
          <line x1="340" y1="260" x2={340 + (920 - 340) * lineProg} y2={260 + (390 - 260) * lineProg} stroke="#cc2920" strokeWidth="6" strokeDasharray="10 6" />
        </svg>
      ) : null}
      {/* Main cutout photo card */}
      <div style={{
        position: "absolute", left: 76, top: 92 + driftA, width: photoB ? 470 : 540, height: 470,
        background: "#f4ede0", padding: "18px 18px 54px 18px",
        transform: `rotate(${-3.5 + (1 - p1) * -6}deg) scale(${0.86 + 0.14 * p1})`,
        boxShadow: "0 20px 44px rgba(0,0,0,0.34)", zIndex: 3,
      }}>
        <img src={staticFile(photoA)} style={{width: "100%", height: "100%", objectFit: "cover"}} />
        <div style={{position: "absolute", left: "50%", top: -12, width: 24, height: 24, borderRadius: 12, background: "#cc2920", transform: "translateX(-50%)", border: "3px solid #f7e4d8"}} />
      </div>
      {/* Secondary overlapping photo */}
      {photoB ? (
        <div style={{
          position: "absolute", right: 72, top: 205 + driftB, width: 390, height: 390,
          background: "#f4ede0", padding: "16px 16px 46px 16px",
          transform: `rotate(${3.8 + (1 - p2) * 8}deg) scale(${0.84 + 0.16 * p2})`,
          boxShadow: "0 20px 44px rgba(0,0,0,0.34)", zIndex: 4,
        }}>
          <img src={staticFile(photoB)} style={{width: "100%", height: "100%", objectFit: "cover"}} />
          <div style={{position: "absolute", left: "50%", top: -11, width: 22, height: 22, borderRadius: 11, background: "#cc2920", transform: "translateX(-50%)", border: "3px solid #f7e4d8"}} />
        </div>
      ) : null}
      {/* Torn-paper headline banner with LIVE highlighter swipe */}
      <div style={{
        position: "absolute", left: photoB ? 270 : 650, top: photoB ? 58 : 210, right: 68, zIndex: 6,
        background: "#f7f1e3", padding: "24px 32px", boxShadow: "0 14px 32px rgba(0,0,0,0.28)",
        borderLeft: "8px solid #cc2920", fontFamily: FONT,
        transform: `translateY(${(1 - p1) * -32}px)`,
      }}>
        <div style={{color: "#b82820", fontWeight: 900, fontSize: 16, letterSpacing: 3, marginBottom: 8}}>{kicker}</div>
        <div style={{color: "#1b1714", fontWeight: 900, fontSize: photoB ? 38 : 44, lineHeight: 1.18}}>
          {parts[0]}
          <span style={{
            position: "relative", display: "inline-block", padding: "0 6px",
            background: `linear-gradient(90deg, #ffe047 ${hlProg}%, transparent ${hlProg}%)`,
          }}>{highlight}</span>
          {parts[1] || ""}
        </div>
        {sub ? <div style={{color: "#4a433b", fontSize: 20, marginTop: 10, fontWeight: 600}}>{sub}</div> : null}
      </div>
      <Vignette strength={0.34} />
      <FilmGrain opacity={0.075} />
      <CutFlash />
    </AbsoluteFill>
  );
};

// 4. Skill 02: ANIMATED MAP ROUTE (Belgrade -> Atlantic -> New York -> Suite 3327!)
export const MapRouteScene: React.FC<{title: string; fromLabel: string; toLabel: string; detail: string; photo?: string}> = ({
  title, fromLabel, toLabel, detail, photo,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const prog = interpolate(frame, [8, 52], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const pinA = spring({frame: frame - 4, fps, config: {damping: 12}});
  const pinB = spring({frame: frame - 44, fps, config: {damping: 12}});
  const pathLen = 820;
  return (
    <AbsoluteFill style={{background: "#e7dcc7", fontFamily: FONT}}>
      <PaperBackdrop tone="cream" bgUrl={safeFile("bgs/bg_cream_graph.jpg")} />
      {/* Stylized Vintage Atlantic + Continents Vector Map */}
      <svg viewBox="0 0 1280 720" style={{position: "absolute", inset: 0, width: "100%", height: "100%"}}>
        {/* Subtle ocean tint */}
        <rect x="0" y="0" width="1280" height="720" fill="rgba(54,88,112,0.16)" />
        {/* North America silhouette */}
        <path d="M60,120 L340,95 L425,210 L405,340 L310,430 L270,510 L170,480 L95,310 Z" fill="#cbbda2" stroke="#857862" strokeWidth="3" />
        {/* Europe silhouette */}
        <path d="M770,130 L1080,105 L1180,220 L1140,390 L980,430 L850,360 L795,245 Z" fill="#cbbda2" stroke="#857862" strokeWidth="3" />
        {/* Latitude/longitude lines */}
        {[180, 360, 540].map((y) => <line key={y} x1="0" y1={y} x2="1280" y2={y} stroke="rgba(60,52,40,0.14)" strokeDasharray="6 8" />)}
        {[320, 640, 960].map((x) => <line key={x} x1={x} y1="0" x2={x} y2="720" stroke="rgba(60,52,40,0.14)" strokeDasharray="6 8" />)}
        {/* Animated curved route Belgrade -> New York */}
        <path
          d="M 960 285 Q 640 90 320 305"
          fill="none" stroke="#c92920" strokeWidth="7" strokeLinecap="round"
          strokeDasharray={pathLen} strokeDashoffset={pathLen * (1 - prog)}
        />
        {/* Origin pin (Belgrade/Europe) */}
        <g transform={`translate(960, 285) scale(${pinA})`}>
          <circle r="14" fill="#c92920" stroke="#fff5eb" strokeWidth="4" />
          <text y="-26" textAnchor="middle" fill="#1f1b17" fontWeight="900" fontSize="22">{fromLabel}</text>
        </g>
        {/* Destination pin (New York) */}
        <g transform={`translate(320, 305) scale(${Math.max(0.01, pinB)})`}>
          <circle r={16 + Math.sin(frame * 0.25) * 4} fill="rgba(201,41,32,0.28)" />
          <circle r="14" fill="#c92920" stroke="#fff5eb" strokeWidth="4" />
          <text y="-28" textAnchor="middle" fill="#1f1b17" fontWeight="900" fontSize="24">{toLabel}</text>
        </g>
      </svg>
      {/* Top title */}
      <div style={{position: "absolute", left: 54, top: 42, background: "#1b1714", padding: "12px 24px", borderLeft: "6px solid #dc3a2e"}}>
        <div style={{color: "#f0b44e", fontSize: 15, fontWeight: 800, letterSpacing: 3}}>GEOGRAPHIC TRACKING</div>
        <div style={{color: "#f8f4ec", fontSize: 30, fontWeight: 900}}>{title}</div>
      </div>
      {/* Destination real photo card */}
      {photo ? (
        <div style={{
          position: "absolute", right: 56, bottom: 52, width: 290, background: "#f7f1e3",
          padding: "12px 12px 42px 12px", boxShadow: "0 16px 38px rgba(0,0,0,0.34)",
          transform: `scale(${Math.max(0.01, pinB)}) rotate(2.5deg)`,
        }}>
          <img src={staticFile(photo)} style={{width: "100%", height: 220, objectFit: "cover"}} />
          <div style={{color: "#1b1714", fontWeight: 900, fontSize: 16, textAlign: "center", marginTop: 10}}>{detail}</div>
        </div>
      ) : null}
      <Vignette strength={0.30} />
      <FilmGrain opacity={0.07} />
      <CutFlash />
    </AbsoluteFill>
  );
};

// 5. Skill 03: DECLASSIFIED DOSSIER + REAL PHOTO + WORD-SYNCED HIGHLIGHT + STAMP
export const DossierHighlightScene: React.FC<{
  kicker: string; headline: string; body: string; highlight: string; stamp: string; photo?: string;
}> = ({kicker, headline, body, highlight, stamp, photo}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const slide = spring({frame, fps, config: {damping: 15}});
  const hlProg = interpolate(frame, [16, 46], [0, 100], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const parts = body.split(highlight);
  return (
    <AbsoluteFill style={{fontFamily: FONT}}>
      <PaperBackdrop tone="cream" bgUrl={safeFile("bgs/bg_cream_graph.jpg")} />
      <div style={{
        position: "absolute", left: 86, right: 86, top: 82, bottom: 82,
        background: "#f7f1e3", border: "3px solid #b5a58d",
        boxShadow: "0 20px 50px rgba(0,0,0,0.28)", padding: "42px 52px",
        transform: `translateY(${(1 - slide) * 50}px)`,
        display: "flex", gap: 40,
      }}>
        <div style={{flex: 1}}>
          <div style={{color: "#a8241d", fontWeight: 900, fontSize: 18, letterSpacing: 3.5}}>{kicker}</div>
          <div style={{height: 3, background: "#a8241d", margin: "12px 0 22px 0"}} />
          <div style={{color: "#1b1714", fontWeight: 900, fontSize: 40, marginBottom: 22}}>{headline}</div>
          <div style={{color: "#2a2520", fontSize: 27, lineHeight: 1.55}}>
            {parts[0]}
            <span style={{
              background: `linear-gradient(90deg, #ffe047 ${hlProg}%, transparent ${hlProg}%)`,
              padding: "2px 6px", fontWeight: 800,
            }}>{highlight}</span>
            {parts[1] || ""}
          </div>
        </div>
        {photo ? (
          <div style={{width: 280, alignSelf: "flex-start", background: "#fff", padding: "10px 10px 28px 10px", boxShadow: "0 10px 24px rgba(0,0,0,0.22)", transform: "rotate(2deg)"}}>
            <img src={staticFile(photo)} style={{width: "100%", height: 320, objectFit: "cover"}} />
            <div style={{color: "#4a4036", fontSize: 13, fontWeight: 800, textAlign: "center", marginTop: 8, letterSpacing: 1.5}}>EXHIBIT A · 1943</div>
          </div>
        ) : null}
      </div>
      <StampSlam text={stamp} startFrame={44} x={910} y={548} />
      <FilmGrain opacity={0.055} />
      <CutFlash />
    </AbsoluteFill>
  );
};

// 6. Skill 04: KINETIC TIMELINE
export const KineticTimelineScene: React.FC<{title: string; events: {year: string; label: string}[]; bgPhoto?: string}> = ({
  title, events, bgPhoto,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const lineW = interpolate(frame, [6, 56], [0, 960], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <AbsoluteFill style={{background: "#1c1815", fontFamily: FONT}}>
      {bgPhoto ? <img src={staticFile(bgPhoto)} style={{width: "100%", height: "100%", objectFit: "cover", opacity: 0.24, filter: "blur(6px)"}} /> : null}
      <div style={{position: "absolute", top: 105, width: "100%", textAlign: "center", color: "#f8f4ec", fontSize: 48, fontWeight: 900, letterSpacing: 2}}>{title}</div>
      <div style={{position: "absolute", left: 160, top: 375, width: 960, height: 6, background: "rgba(255,255,255,0.18)"}} />
      <div style={{position: "absolute", left: 160, top: 375, width: lineW, height: 6, background: "#f0b44e"}} />
      {events.map((ev, i) => {
        const trigger = 10 + i * 13;
        const p = spring({frame: frame - trigger, fps, config: {damping: 12}});
        const x = 160 + (960 / Math.max(1, events.length - 1)) * i;
        return (
          <div key={ev.year} style={{position: "absolute", left: x, top: 378, transform: `translate(-50%, -50%) scale(${Math.max(0.01, p)})`, textAlign: "center"}}>
            <div style={{color: "#f0b44e", fontWeight: 900, fontSize: 34, marginBottom: 42}}>{ev.year}</div>
            <div style={{width: 28, height: 28, borderRadius: 14, background: "#dc3a2e", border: "4px solid #f8e3be", margin: "-36px auto 26px auto"}} />
            <div style={{color: "#f5f0e6", fontWeight: 700, fontSize: 22, width: 190}}>{ev.label}</div>
          </div>
        );
      })}
      <Vignette strength={0.52} />
      <FilmGrain opacity={0.06} />
      <CutFlash />
    </AbsoluteFill>
  );
};

// 7. Skill 05: SPLIT COUNTER COMPARE (auto-fit + live ticking counter!)
export const CounterSplitScene: React.FC<{
  title: string; leftTitle: string; leftNum: number; leftSuffix?: string; leftPhoto: string;
  rightTitle: string; rightText: string; rightPhoto: string;
}> = ({title, leftTitle, leftNum, leftSuffix = "", leftPhoto, rightTitle, rightText, rightPhoto}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pL = spring({frame, fps, config: {damping: 14}});
  const pR = spring({frame: frame - 8, fps, config: {damping: 14}});
  const curVal = Math.round(interpolate(frame, [8, 42], [0, leftNum], {extrapolateLeft: "clamp", extrapolateRight: "clamp"}));
  return (
    <AbsoluteFill style={{background: "#161412", fontFamily: FONT}}>
      {/* Left half real photo */}
      <div style={{position: "absolute", left: 0, top: 0, width: "50%", height: "100%", overflow: "hidden", transform: `translateX(${(1 - pL) * -60}px)`}}>
        <img src={staticFile(leftPhoto)} style={{width: "100%", height: "100%", objectFit: "cover", filter: "brightness(0.42)"}} />
        <AbsoluteFill style={{alignItems: "center", justifyContent: "center", flexDirection: "column"}}>
          <div style={{color: "#f0b44e", fontSize: 22, fontWeight: 800, letterSpacing: 3}}>{leftTitle}</div>
          <div style={{color: "#ffffff", fontSize: 96, fontWeight: 900, marginTop: 10}}>{curVal}{leftSuffix}</div>
        </AbsoluteFill>
      </div>
      {/* Right half real photo */}
      <div style={{position: "absolute", right: 0, top: 0, width: "50%", height: "100%", overflow: "hidden", transform: `translateX(${(1 - pR) * 60}px)`}}>
        <img src={staticFile(rightPhoto)} style={{width: "100%", height: "100%", objectFit: "cover", filter: "brightness(0.42)"}} />
        <AbsoluteFill style={{alignItems: "center", justifyContent: "center", flexDirection: "column"}}>
          <div style={{color: "#ff8c78", fontSize: 22, fontWeight: 800, letterSpacing: 3}}>{rightTitle}</div>
          <div style={{color: "#ffffff", fontSize: 78, fontWeight: 900, marginTop: 10}}>{rightText}</div>
        </AbsoluteFill>
      </div>
      {/* Center divider + top banner */}
      <div style={{position: "absolute", left: "50%", top: 0, width: 6, height: "100%", background: "#dc3a2e", transform: "translateX(-50%)"}} />
      <div style={{position: "absolute", left: "50%", top: 44, transform: "translateX(-50%)", background: "rgba(18,15,14,0.92)", padding: "12px 30px", color: "#f8f4ec", fontWeight: 900, fontSize: 28, letterSpacing: 2, borderBottom: "4px solid #f0b44e"}}>{title}</div>
      <div style={{position: "absolute", left: "50%", top: "50%", transform: "translate(-50%,-50%)", width: 68, height: 68, borderRadius: 34, background: "#dc3a2e", border: "4px solid #fff2e6", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontWeight: 900, fontSize: 24}}>VS</div>
      <FilmGrain opacity={0.07} />
      <CutFlash />
    </AbsoluteFill>
  );
};

// 8. Skill 06: REAL MOVING ARCHIVE.ORG B-ROLL + TACTICAL CALLOUT RETICLE
export const BRollCalloutScene: React.FC<{videoFile: string; label: string; sub?: string}> = ({videoFile, label, sub = "ARCHIVAL FOOTAGE"}) => {
  const frame = useCurrentFrame();
  const zoom = interpolate(frame, [0, 140], [1.02, 1.09], {extrapolateRight: "clamp"});
  const brOp = interpolate(frame, [0, 10], [0, 1], {extrapolateRight: "clamp"});
  return (
    <AbsoluteFill style={{background: "#12100e"}}>
      <OffthreadVideo src={staticFile(videoFile)} style={{width: "100%", height: "100%", objectFit: "cover", transform: `scale(${zoom})`, filter: "contrast(1.1) saturate(0.82)"}} muted />
      {/* Subtle animated viewfinder corner brackets */}
      <div style={{position: "absolute", inset: 34, opacity: brOp * 0.72, pointerEvents: "none"}}>
        <div style={{position: "absolute", left: 0, top: 0, width: 42, height: 42, borderLeft: "4px solid #f0b44e", borderTop: "4px solid #f0b44e"}} />
        <div style={{position: "absolute", right: 0, top: 0, width: 42, height: 42, borderRight: "4px solid #f0b44e", borderTop: "4px solid #f0b44e"}} />
        <div style={{position: "absolute", left: 0, bottom: 0, width: 42, height: 42, borderLeft: "4px solid #f0b44e", borderBottom: "4px solid #f0b44e"}} />
        <div style={{position: "absolute", right: 0, bottom: 0, width: 42, height: 42, borderRight: "4px solid #f0b44e", borderBottom: "4px solid #f0b44e"}} />
      </div>
      <CornerTag label={label} sub={sub} />
      <Vignette strength={0.50} />
      <FilmGrain opacity={0.09} />
      <CutFlash />
    </AbsoluteFill>
  );
};

// 9. TRIPLE PANEL KINETIC INVENTIONS SPLIT (Remote Control | Wireless | Electricity)
export const TripleSplitScene: React.FC<{items: {photo: string; label: string}[]}> = ({items}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: "#161311", fontFamily: FONT, flexDirection: "row", display: "flex"}}>
      {items.slice(0, 3).map((it, i) => {
        const p = spring({frame: frame - i * 16, fps, config: {damping: 13}});
        const z = interpolate(frame, [i * 16, i * 16 + 120], [1.0, 1.09], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
        return (
          <div key={it.label} style={{
            flex: 1, height: "100%", overflow: "hidden", position: "relative",
            borderRight: i < 2 ? "5px solid #dc3a2e" : "none",
            opacity: Math.max(0.15, p), transform: `translateY(${(1 - p) * 60}px)`,
          }}>
            <img src={staticFile(it.photo)} style={{width: "100%", height: "100%", objectFit: "cover", transform: `scale(${z})`, filter: "brightness(0.74)"}} />
            <div style={{position: "absolute", left: 20, right: 20, bottom: 48, background: "rgba(18,14,12,0.88)", borderLeft: "5px solid #f0b44e", padding: "12px 16px", color: "#f8f4ec", fontSize: 23, fontWeight: 900, textAlign: "center"}}>{it.label}</div>
          </div>
        );
      })}
      <FilmGrain opacity={0.07} />
      <CutFlash />
    </AbsoluteFill>
  );
};

// 10. ANIMATED RED-STRING EVIDENCE CORKBOARD
export const EvidenceCorkboardScene: React.FC<{title: string; cards: {photo: string; label: string}[]; stamp?: string}> = ({title, cards, stamp = "CLASSIFIED"}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const slots = [
    {x: 245, y: 240, r: -4},
    {x: 640, y: 215, r: 3},
    {x: 1020, y: 255, r: -3.5},
    {x: 640, y: 505, r: 1.8},
  ];
  const edges = [[0, 1], [1, 2], [2, 3], [3, 0]];
  return (
    <AbsoluteFill style={{fontFamily: FONT}}>
      <PaperBackdrop tone="wood" bgUrl={safeFile("bgs/bg_deep_wood.jpg")} />
      <div style={{position: "absolute", top: 26, left: 48, background: "#1b1612", padding: "8px 20px", borderLeft: "5px solid #dc3a2e", color: "#f8f4ec", fontSize: 22, fontWeight: 900, letterSpacing: 2}}>{title}</div>
      <svg style={{position: "absolute", inset: 0, width: "100%", height: "100%"}}>
        {edges.map(([a, b], idx) => {
          const p = interpolate(frame, [12 + idx * 10, 26 + idx * 10], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
          return <line key={idx} x1={slots[a].x} y1={slots[a].y} x2={slots[a].x + (slots[b].x - slots[a].x) * p} y2={slots[a].y + (slots[b].y - slots[a].y) * p} stroke="#e02e24" strokeWidth="5" />;
        })}
      </svg>
      {cards.slice(0, 4).map((c, i) => {
        const s = slots[i];
        const pop = spring({frame: frame - i * 7, fps, config: {damping: 12}});
        return (
          <div key={c.label} style={{
            position: "absolute", left: s.x, top: s.y, width: 250, background: "#f4ede0",
            padding: "10px 10px 36px 10px", boxShadow: "0 16px 34px rgba(0,0,0,0.45)",
            transform: `translate(-50%,-50%) rotate(${s.r}deg) scale(${Math.max(0.01, pop)})`,
          }}>
            <img src={staticFile(c.photo)} style={{width: "100%", height: 155, objectFit: "cover"}} />
            <div style={{color: "#1e1915", fontWeight: 900, fontSize: 16, textAlign: "center", marginTop: 8}}>{c.label}</div>
            <div style={{position: "absolute", left: "50%", top: -9, width: 18, height: 18, borderRadius: 9, background: "#dc2e24", transform: "translateX(-50%)", border: "2px solid #ffe4d8"}} />
          </div>
        );
      })}
      <StampSlam text={stamp} startFrame={54} x={1020} y={585} />
      <Vignette strength={0.48} />
      <FilmGrain opacity={0.07} />
      <CutFlash />
    </AbsoluteFill>
  );
};
