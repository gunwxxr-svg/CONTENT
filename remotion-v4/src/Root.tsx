import React from "react";
import {AbsoluteFill, Audio, Composition, Sequence, staticFile, useCurrentFrame} from "remotion";
import {TransitionSeries, linearTiming} from "@remotion/transitions";
import {fade} from "@remotion/transitions/fade";
import {BrandBadge} from "./components/Effects";
import {
  BRollCalloutScene,
  CounterSplitScene,
  DossierHighlightScene,
  EvidenceCorkboardScene,
  KineticTimelineScene,
  MapRouteScene,
  OpeningTitleScene,
  StudioHostScene,
  TripleSplitScene,
  VoxCollageScene,
} from "./components/Scenes";

export interface StoryboardBeat {
  kind: string;
  brandLabel?: string;
  startSec: number;
  endSec: number;
  props: Record<string, any>;
}

const DEFAULT_STORYBOARD: {fps: number; totalSec: number; kicker?: string; audioFile?: string; beats: StoryboardBeat[]} = {
  fps: 24,
  totalSec: 12,
  kicker: "RELATEFILES · CASE 01",
  beats: [
    {kind: "title", brandLabel: "CASE 01", startSec: 0, endSec: 4, props: {kicker: "RELATEFILES · CASE 01", title: "THE NIKOLA TESLA FILES", subtitle: "Part 1 · Forced-Aligned v5"}},
    {kind: "vox", brandLabel: "100 YEARS AHEAD", startSec: 4, endSec: 8, props: {photoA: "photos/tesla_portrait.jpg", photoB: "photos/tesla_colorado.jpg", headline: "100 YEARS AHEAD", highlight: "100 YEARS", kicker: "VOX COLLAGE"}},
    {kind: "studio", brandLabel: "RELATEFILES STUDIO", startSec: 8, endSec: 12, props: {}},
  ],
};

// Dynamic narration-locked composition WITH smooth crossfades + ONE consistent locked lower-left BrandBadge!
const TeslaPart1V4: React.FC<{storyboard?: typeof DEFAULT_STORYBOARD}> = ({storyboard}) => {
  const sb = storyboard || DEFAULT_STORYBOARD;
  const fps = sb.fps || 24;
  const frame = useCurrentFrame();
  const tNow = frame / fps;
  const activeBeat = sb.beats.find((b) => tNow >= b.startSec && tNow < b.endSec) || sb.beats[sb.beats.length - 1];
  const TRANS = 6; // silky 0.25s cross-dissolve between beats!

  const renderBeat = (b: StoryboardBeat) => {
    if (b.kind === "title") return <OpeningTitleScene {...(b.props as any)} />;
    if (b.kind === "studio") return <StudioHostScene {...(b.props as any)} />;
    if (b.kind === "vox") return <VoxCollageScene {...(b.props as any)} />;
    if (b.kind === "triple") return <TripleSplitScene {...(b.props as any)} />;
    if (b.kind === "map") return <MapRouteScene {...(b.props as any)} />;
    if (b.kind === "counter") return <CounterSplitScene {...(b.props as any)} />;
    if (b.kind === "dossier") return <DossierHighlightScene {...(b.props as any)} />;
    if (b.kind === "corkboard") return <EvidenceCorkboardScene {...(b.props as any)} />;
    if (b.kind === "broll") return <BRollCalloutScene {...(b.props as any)} />;
    if (b.kind === "timeline") return <KineticTimelineScene {...(b.props as any)} />;
    return <OpeningTitleScene kicker="RELATEFILES" title="NIKOLA TESLA" />;
  };

  return (
    <AbsoluteFill style={{backgroundColor: "#14110f"}}>
      {sb.audioFile ? <Audio src={staticFile(sb.audioFile)} /> : null}
      <TransitionSeries>
        {sb.beats.map((b, i) => {
          const isLast = i === sb.beats.length - 1;
          const startF = Math.round(b.startSec * fps);
          const endF = Math.round(b.endSec * fps);
          const baseDur = Math.max(12, endF - startF);
          // Pad non-last beats by TRANS so total timeline length stays 100.0% EXACT to audio!
          const seqDur = isLast ? baseDur : baseDur + TRANS;
          return (
            <React.Fragment key={i}>
              <TransitionSeries.Sequence durationInFrames={seqDur}>
                {renderBeat(b)}
              </TransitionSeries.Sequence>
              {!isLast ? (
                <TransitionSeries.Transition presentation={fade()} timing={linearTiming({durationInFrames: TRANS})} />
              ) : null}
            </React.Fragment>
          );
        })}
      </TransitionSeries>
      {/* ONE UNIVERSAL LOCKED BRANDING CORNER (lower-left!) on every beat except opening wood title */}
      {activeBeat && activeBeat.kind !== "title" ? (
        <BrandBadge
          label={activeBeat.brandLabel || "RELATEFILES"}
          kicker={sb.kicker || "RELATEFILES · CASE 01"}
          beatStartFrame={Math.round(activeBeat.startSec * fps)}
        />
      ) : null}
    </AbsoluteFill>
  );
};

export const RemotionRoot: React.FC = () => (
  <>
    {/* === 6 INDIVIDUAL SKILL PREVIEW COMPOSITIONS === */}
    <Composition
      id="Preview01VoxCollage"
      component={() => (
        <VoxCollageScene
          photoA="photos/tesla_portrait.jpg"
          photoB="photos/tesla_colorado.jpg"
          headline="Envisioned 100 Years Ahead"
          highlight="100 Years"
          kicker="SKILL 01 · VOX PAPER COLLAGE"
          sub="Layered cut-outs, red string & live highlighter"
        />
      )}
      durationInFrames={96} fps={24} width={1280} height={720}
    />
    <Composition
      id="Preview02MapRoute"
      component={() => (
        <MapRouteScene
          title="BELGRADE TO NEW YORK"
          fromLabel="BELGRADE"
          toLabel="NEW YORK · 3327"
          detail="HOTEL NEW YORKER"
          photo="photos/hotel_new_yorker.jpg"
        />
      )}
      durationInFrames={96} fps={24} width={1280} height={720}
    />
    <Composition
      id="Preview03DossierHighlight"
      component={() => (
        <DossierHighlightScene
          kicker="SKILL 03 · DECLASSIFIED DOSSIER"
          headline="FBI Entered Suite 3327"
          body="Within hours of Nikola Tesla's death, federal agents seized trunks of secret notebooks and classified electrical research."
          highlight="seized trunks of secret notebooks"
          stamp="SEIZED"
          photo="photos/fbi_building.jpg"
        />
      )}
      durationInFrames={96} fps={24} width={1280} height={720}
    />
    <Composition
      id="Preview04KineticTimeline"
      component={() => (
        <KineticTimelineScene
          title="SKILL 04 · KINETIC TIMELINE"
          events={[
            {year: "1899", label: "Colorado Lab"},
            {year: "1901", label: "Wardenclyffe"},
            {year: "1943", label: "FBI Seizure"},
            {year: "2016", label: "Partial Release"},
          ]}
          bgPhoto="photos/wireless_tower.jpg"
        />
      )}
      durationInFrames={96} fps={24} width={1280} height={720}
    />
    <Composition
      id="Preview05CounterSplit"
      component={() => (
        <CounterSplitScene
          title="SKILL 05 · SPLIT COUNTER COMPARE"
          leftTitle="YEARS IN SUITE 3327"
          leftNum={9}
          leftSuffix=" YRS"
          leftPhoto="photos/hotel_new_yorker.jpg"
          rightTitle="PAID BILLS AT DEATH"
          rightText="$0"
          rightPhoto="photos/unpaid_ledger.jpg"
        />
      )}
      durationInFrames={96} fps={24} width={1280} height={720}
    />
    <Composition
      id="Preview06BRollCallout"
      component={() => (
        <BRollCalloutScene
          videoFile="broll/broll_newyork_vintage.mp4"
          label="NEW YORK CITY · 1940s"
          sub="SKILL 06 · REAL ARCHIVAL B-ROLL"
        />
      )}
      durationInFrames={96} fps={24} width={1280} height={720}
    />

    {/* === MASTER PART 1 NARRATION-LOCKED DOCUMENTARY === */}
    <Composition
      id="TeslaPart1V4"
      component={TeslaPart1V4}
      durationInFrames={2800}
      fps={24}
      width={1280}
      height={720}
      defaultProps={{storyboard: DEFAULT_STORYBOARD}}
      calculateMetadata={({props}) => {
        const sb = props.storyboard || DEFAULT_STORYBOARD;
        return {
          fps: sb.fps || 24,
          durationInFrames: Math.max(96, Math.ceil((sb.totalSec || 12) * (sb.fps || 24))),
        };
      }}
    />
  </>
);
