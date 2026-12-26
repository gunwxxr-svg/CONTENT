#!/usr/bin/env bash
# Unified ZulunX Live streamer (ported & upgraded from razpreetwander/NOTORIOUSLIVE).
# Supports TWO modes:
#   MODE=video -> downloads asset from GitHub Release and loops live to YouTube RTMP
#   MODE=game  -> launches AI Snake (or custom_url) on Xvfb + Chromium with dynamic camera & streams live
#
# Env vars:
#   MODE             video | game (default: video)
#   SOURCE_REPO      e.g. gunwxxr-svg/CONTENT or razpreetwander/NOTORIOUSLIVE
#   RELEASE_TAG      release tag for MODE=video (e.g. video3.mp4 or zulunx-xxx)
#   ASSET_PATTERN    filename pattern (default: *.mp4)
#   GAME             snake | custom_url (default: snake)
#   GAME_URL         URL when GAME=custom_url
#   CAM_MODE         follow | wide (default: follow)
#   CAM_ZOOM         float 1.0..2.2 (default: 1.22)
#   LAYOUT           16x9 | 9x16 | original (default: 16x9)
#   DURATION_MINUTES minutes to run (0 = unlimited until cancelled; default: 60)
#   BITRATE          video bitrate (default: 2500k)
#   DRY_RUN          true | false (true = writes 10s out/preview.mp4 instead of streaming RTMP)
#   YT_STREAM_KEY    YouTube RTMP stream key (required when DRY_RUN=false)
set -euo pipefail

MODE="${MODE:-video}"
SOURCE_REPO="${SOURCE_REPO:-gunwxxr-svg/CONTENT}"
RELEASE_TAG="${RELEASE_TAG:-video3.mp4}"
ASSET_PATTERN="${ASSET_PATTERN:-*.mp4}"
GAME="${GAME:-snake}"
GAME_URL="${GAME_URL:-}"
CAM_MODE="${CAM_MODE:-follow}"
CAM_ZOOM="${CAM_ZOOM:-1.22}"
LAYOUT="${LAYOUT:-16x9}"
DURATION_MINUTES="${DURATION_MINUTES:-60}"
BITRATE="${BITRATE:-2500k}"
DRY_RUN="${DRY_RUN:-false}"
YT_STREAM_KEY="${YT_STREAM_KEY:-}"

mkdir -p out inputs

# Compute target frame dimensions
case "$LAYOUT" in
  9x16) W=720; H=1280 ;;
  *)    W=1280; H=720 ;;
esac

# Build timeout / output destination
MAXRATE="$BITRATE"
BUFSIZE="5000k"
if [ "$DRY_RUN" = "true" ]; then
  echo "[ZulunX] DRY_RUN enabled -> recording 10s sample to out/preview.mp4"
  DUR_ARGS=(-t 10)
  OUT_ARGS=(-f mp4 -movflags +faststart out/preview.mp4)
  RUN_PREFIX=()
else
  if [ -z "$YT_STREAM_KEY" ]; then
    echo "ERROR: YT_STREAM_KEY secret is empty! Add YT_STREAM_KEY_ZULUNX in GitHub Repo Secrets."
    exit 1
  fi
  DUR_ARGS=()
  OUT_ARGS=(-f flv "rtmp://a.rtmp.youtube.com/live2/${YT_STREAM_KEY}")
  if [ "$DURATION_MINUTES" -gt 0 ] 2>/dev/null; then
    echo "[ZulunX] Streaming for ${DURATION_MINUTES} min (clean auto-stop)..."
    RUN_PREFIX=(timeout --signal=INT "${DURATION_MINUTES}m")
  else
    echo "[ZulunX] Streaming until manually cancelled..."
    RUN_PREFIX=()
  fi
fi

run_ffmpeg() {
  local rc=0
  "${RUN_PREFIX[@]}" ffmpeg -y -hide_banner -loglevel warning "$@" || rc=$?
  # exit 124 (timeout) or 255/130 (SIGINT clean stop from timeout) is SUCCESS for scheduled live stream!
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 124 ] || [ "$rc" -eq 130 ] || [ "$rc" -eq 255 ]; then
    echo "[ZulunX] Stream ended cleanly (exit=$rc)."
    return 0
  fi
  echo "[ZulunX] Stream exited with error code $rc."
  return "$rc"
}

if [ "$MODE" = "video" ]; then
  echo "[ZulunX] Downloading release '${RELEASE_TAG}' from '${SOURCE_REPO}' (${ASSET_PATTERN})..."
  gh release download "$RELEASE_TAG" -R "$SOURCE_REPO" -p "$ASSET_PATTERN" --dir inputs --clobber
  VIDEO_FILE="$(find inputs -maxdepth 1 -type f \( -iname '*.mp4' -o -iname '*.mkv' -o -iname '*.mov' \) | head -n 1)"
  if [ -z "$VIDEO_FILE" ]; then
    echo "ERROR: No video file downloaded from ${SOURCE_REPO}@${RELEASE_TAG}"
    exit 1
  fi
  ls -lh "$VIDEO_FILE"

  # Detect whether input already has an audio track
  HAS_AUDIO="$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$VIDEO_FILE" | head -n 1 || true)"

  VF_ARGS=()
  case "$LAYOUT" in
    16x9) VF_ARGS=(-vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=black") ;;
    9x16) VF_ARGS=(-vf "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280") ;;
    *)    VF_ARGS=() ;;
  esac

  if [ -n "$HAS_AUDIO" ]; then
    run_ffmpeg -re -stream_loop -1 -i "$VIDEO_FILE" \
      "${VF_ARGS[@]}" \
      -c:v libx264 -preset veryfast -b:v "$BITRATE" -maxrate "$MAXRATE" -bufsize "$BUFSIZE" \
      -pix_fmt yuv420p -g 60 -keyint_min 60 \
      -c:a aac -b:a 128k -ar 44100 \
      "${DUR_ARGS[@]}" "${OUT_ARGS[@]}"
  else
    # YouTube Live requires an audio track even if source video is silent
    run_ffmpeg -re -stream_loop -1 -i "$VIDEO_FILE" \
      -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=44100 \
      -map 0:v:0 -map 1:a:0 \
      "${VF_ARGS[@]}" \
      -c:v libx264 -preset veryfast -b:v "$BITRATE" -maxrate "$MAXRATE" -bufsize "$BUFSIZE" \
      -pix_fmt yuv420p -g 60 -keyint_min 60 \
      -c:a aac -b:a 128k -ar 44100 \
      "${DUR_ARGS[@]}" "${OUT_ARGS[@]}"
  fi

elif [ "$MODE" = "game" ]; then
  echo "[ZulunX] Starting Xvfb :99 (${W}x${H}) + game='${GAME}' cam='${CAM_MODE}' zoom='${CAM_ZOOM}'"
  export DISPLAY=:99
  Xvfb :99 -screen 0 "${W}x${H}x24" -nolisten tcp >/tmp/xvfb.log 2>&1 &
  XVFB_PID=$!
  trap 'kill "$GAME_PID" "$XVFB_PID" >/dev/null 2>&1 || true' EXIT
  sleep 2

  node scripts/launch_game.mjs "$GAME" "$GAME_URL" "$CAM_MODE" "$CAM_ZOOM" "$W" "$H" >/tmp/game.log 2>&1 &
  GAME_PID=$!
  sleep 4

  # Subtle warm lo-fi synth bed so YouTube Live always gets pleasant valid stereo audio
  run_ffmpeg -thread_queue_size 512 \
    -f x11grab -draw_mouse 0 -framerate 30 -video_size "${W}x${H}" -i :99.0 \
    -f lavfi -i "aevalsrc='0.06*sin(2*PI*110*t)+0.04*sin(2*PI*164.8*t)+0.03*sin(2*PI*220*t)*sin(2*PI*0.25*t)':s=44100:c=stereo" \
    -map 0:v:0 -map 1:a:0 \
    -c:v libx264 -preset veryfast -tune zerolatency -b:v "$BITRATE" -maxrate "$MAXRATE" -bufsize "$BUFSIZE" \
    -pix_fmt yuv420p -g 60 -keyint_min 60 \
    -c:a aac -b:a 128k -ar 44100 \
    "${DUR_ARGS[@]}" "${OUT_ARGS[@]}"
else
  echo "ERROR: Invalid MODE='$MODE'. Use 'video' or 'game'."
  exit 1
fi

if [ "$DRY_RUN" = "true" ] && [ -f out/preview.mp4 ]; then
  ls -lh out/preview.mp4
  ffmpeg -y -v error -i out/preview.mp4 -ss 3 -frames:v 1 -q:v 2 out/preview_frame.jpg || true
fi
