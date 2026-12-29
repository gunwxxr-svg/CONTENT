import React from "react";
import {AbsoluteFill, interpolate, useCurrentFrame} from "remotion";

export const FilmGrain: React.FC<{opacity?: number}> = ({opacity = 0.08}) => {
  const frame = useCurrentFrame();
  const seed = (frame % 12) + 1;
  return (
    <AbsoluteFill style={{pointerEvents: "none", opacity, mixBlendMode: "overlay"}}>
      <svg width="100%" height="100%" viewBox="0 0 1280 720" preserveAspectRatio="none">
        <filter id={`grain-${seed}`}>
          <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" seed={seed} stitchTiles="stitch" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="1280" height="720" filter={`url(#grain-${seed})`} />
      </svg>
    </AbsoluteFill>
  );
};

export const Vignette: React.FC<{strength?: number}> = ({strength = 0.58}) => (
  <AbsoluteFill
    style={{
      pointerEvents: "none",
      background: `radial-gradient(ellipse at 50% 48%, rgba(0,0,0,0) 46%, rgba(8,6,6,${strength}) 100%)`,
    }}
  />
);

export const CutFlash: React.FC<{durationFrames?: number}> = ({durationFrames = 6}) => {
  const frame = useCurrentFrame();
  const op = interpolate(frame, [0, durationFrames], [0.55, 0], {extrapolateRight: "clamp"});
  if (op <= 0.01) return null;
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        opacity: op,
        background: "linear-gradient(125deg, rgba(255,168,78,0.85) 0%, rgba(212,68,40,0.45) 45%, rgba(0,0,0,0) 100%)",
        mixBlendMode: "screen",
      }}
    />
  );
};

export const PaperBackdrop: React.FC<{tone?: "cream" | "news" | "wood"; bgUrl?: string}> = ({tone = "cream", bgUrl}) => {
  const palette = {
    cream: "linear-gradient(135deg, #efe8d8 0%, #e1d6bf 100%)",
    news: "linear-gradient(135deg, #d7ccb6 0%, #c6b89e 100%)",
    wood: "linear-gradient(135deg, #3a291f 0%, #1d1510 100%)",
  };
  return (
    <AbsoluteFill style={{background: palette[tone]}}>
      {bgUrl ? (
        <img
          src={bgUrl}
          style={{width: "100%", height: "100%", objectFit: "cover", opacity: tone === "wood" ? 0.68 : 0.85}}
        />
      ) : null}
      {tone === "cream" ? (
        <AbsoluteFill
          style={{
            backgroundImage:
              "linear-gradient(rgba(120,104,80,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(120,104,80,0.08) 1px, transparent 1px)",
            backgroundSize: "34px 34px",
          }}
        />
      ) : null}
    </AbsoluteFill>
  );
};

export const BrandBadge: React.FC<{label: string; kicker?: string; beatStartFrame?: number}> = ({
  label,
  kicker = "RELATEFILES · CASE 01",
  beatStartFrame = 0,
}) => {
  const frame = useCurrentFrame();
  const rel = Math.max(0, frame - beatStartFrame);
  const x = interpolate(rel, [0, 10], [-18, 0], {extrapolateRight: "clamp"});
  const op = interpolate(rel, [0, 8], [0.45, 1], {extrapolateRight: "clamp"});
  return (
    <div
      style={{
        position: "absolute",
        left: 44,
        bottom: 38,
        zIndex: 50,
        pointerEvents: "none",
        transform: `translateX(${x}px)`,
        opacity: op,
        background: "rgba(15, 13, 12, 0.86)",
        borderLeft: "5px solid #dc3a2e",
        padding: "9px 20px 9px 16px",
        fontFamily: "DejaVu Sans, Liberation Sans, sans-serif",
        boxShadow: "0 8px 24px rgba(0,0,0,0.45)",
      }}
    >
      <div style={{color: "#f0b44e", fontWeight: 800, fontSize: 12, letterSpacing: 2.6, lineHeight: 1.2}}>{kicker}</div>
      <div style={{color: "#f8f4ec", fontWeight: 900, fontSize: 20, letterSpacing: 1.2, marginTop: 2, lineHeight: 1.2}}>{label}</div>
    </div>
  );
};

export const CornerTag: React.FC<{label: string; sub?: string}> = ({label, sub}) => (
  <BrandBadge label={label} kicker={sub || "RELATEFILES · CASE 01"} />
);

export const StampSlam: React.FC<{text: string; startFrame: number; x?: number; y?: number}> = ({text, startFrame, x = 940, y = 520}) => {
  const frame = useCurrentFrame();
  const rel = frame - startFrame;
  if (rel < 0) return null;
  const sc = interpolate(rel, [0, 4, 8], [1.9, 0.94, 1.0], {extrapolateRight: "clamp"});
  const op = interpolate(rel, [0, 3], [0, 1], {extrapolateRight: "clamp"});
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(-50%, -50%) rotate(-9deg) scale(${sc})`,
        opacity: op,
        border: "6px solid #b8231d",
        padding: "8px 26px",
        color: "#b8231d",
        fontFamily: "DejaVu Sans, Liberation Sans, sans-serif",
        fontWeight: 900,
        fontSize: 34,
        letterSpacing: 4,
        background: "rgba(246, 240, 228, 0.62)",
        boxShadow: "0 4px 12px rgba(0,0,0,0.18)",
      }}
    >
      {text}
    </div>
  );
};
