import {Config} from '@remotion/cli/config';
import path from 'path';
import webpack from 'webpack';
// Mac: use Metal (angle); Linux CI: headless Chromium SwiftShader (swangle).
if (process.platform === 'darwin') Config.setChromiumOpenGlRenderer('angle');
else Config.setChromiumOpenGlRenderer('swangle');
// @story = src/videos/<VIDEO> (render.command sets VIDEO).
// LIGHT: REMOTION_LOOK=lite (default) | full. "full" swaps engine/chars for engine/chars_full (face light + brush line weight).
Config.overrideWebpackConfig((c) => {
  const v = process.env.VIDEO || '01_example';
  const full = process.env.REMOTION_LOOK === 'full';
  const plugins = [
    ...(c.plugins ?? []),
    new webpack.DefinePlugin({
      'process.env.ANIM_ASPECT': JSON.stringify(process.env.ANIM_ASPECT || '9:16'),
      'process.env.ANIM_SWANGLE': JSON.stringify(process.env.GL === 'swangle' || process.platform === 'linux' ? '1' : ''),
    }),
    ...(full ? [new webpack.NormalModuleReplacementPlugin(/(^|\/)chars\/(rig|charparts|faceLight)$/, (r: any) => { r.request = r.request.replace(/chars\/(rig|charparts|faceLight)$/, 'chars_full/$1'); })] : []),
  ];
  return {...c, plugins, resolve: {...c.resolve, alias: {...(c.resolve?.alias ?? {}), '@story': path.resolve(process.cwd(), 'src/videos', v)}}};
});
