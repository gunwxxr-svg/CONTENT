// Registers the video chosen by the VIDEO env var (render.command asks). Story = src/videos/<VIDEO>/.
import {Composition} from 'remotion';
import {Video, TOTAL} from './engine/render/Video';
const WIDE = typeof process !== 'undefined' && process.env?.ANIM_ASPECT === '16:9';
export const Root = () => (<>
  <Composition id="Video" component={Video} durationInFrames={TOTAL} fps={30} width={WIDE ? 1920 : 1080} height={WIDE ? 1080 : 1920} />
  <Composition id="Preview" component={Video} durationInFrames={TOTAL} fps={30} width={WIDE ? 960 : 540} height={WIDE ? 540 : 960} />
</>);
