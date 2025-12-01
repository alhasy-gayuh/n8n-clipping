"""
Reaction-Style Video Pipeline (Dual Video Layout) - FIXED
==========================================================
Creates videos with main content on top + reaction/gameplay/B-roll on bottom
"""

import json
import subprocess
import sys
from pathlib import Path
import re
import math
from typing import List, Dict, Optional

# =====================================
#  CONFIG
# =====================================

class Config:
    # Clip settings
    MIN_CLIP_DURATION = 30
    MAX_CLIP_DURATION = 50

    # Layout settings (65:35 ratio)
    OUTPUT_WIDTH = 1080
    OUTPUT_HEIGHT = 1920
    TOP_HEIGHT = 1248      # 65% of 1920 = 1248px (main content)
    BOTTOM_HEIGHT = 672    # 35% of 1920 = 672px (reaction)

    # Caption settings
    MAX_WORDS_PER_CAPTION = 3
    FONT_NAME = "Arial Black"
    FONT_SIZE = 64
    PRIMARY_COLOR = "&H00FFFFFF"
    OUTLINE_COLOR = "&H00000000"
    OUTLINE_WIDTH = 3
    CAPTION_ALIGNMENT = 5
    CAPTION_MARGIN_V = 500

    # Video quality
    VIDEO_PRESET = "medium"
    VIDEO_CRF = 20
    AUDIO_BITRATE = "192k"

    # Effects
    USE_ZOOM_TOP = True
    USE_ZOOM_BOTTOM = False
    ZOOM_SPEED = 0.002
    USE_COLOR_GRADING = True
    SATURATION = 1.2
    CONTRAST = 1.05


# =====================================
#  TRANSCRIPTION
# =====================================

def transcribe_video(video_path: Path) -> Path:
    """Transcribe main video using Whisper."""
    json_output = video_path.with_suffix('.json')

    if json_output.exists():
        print(f"[✓] Transcript exists: {json_output.name}")
        return json_output

    print(f"[→] Transcribing {video_path.name}...")

    cmd = [
        "whisper",
        str(video_path),
        "--model", "base",
        "--language", "id",
        "--output_format", "json",
        "--output_dir", str(video_path.parent)
    ]

    try:
        subprocess.run(cmd, check=True)
        print(f"[✓] Transcription complete")
        return json_output
    except subprocess.CalledProcessError:
        print("[!] Whisper failed. Install: pip install openai-whisper")
        sys.exit(1)


# =====================================
#  CLIP SPLITTING
# =====================================

def split_into_clips(transcript_path: Path) -> List[Dict]:
    """Smart clip splitting based on natural pauses."""
    with open(transcript_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    segments = data["segments"]
    clips = []
    buffer = []
    start = None

    for seg in segments:
        if start is None:
            start = seg["start"]
        buffer.append(seg)

        dur = seg["end"] - start

        # Check for natural pause
        next_idx = segments.index(seg) + 1
        has_pause = False
        if next_idx < len(segments):
            gap = segments[next_idx]["start"] - seg["end"]
            has_pause = gap > 1.0

        # Create clip at natural pause within duration range
        if dur >= Config.MIN_CLIP_DURATION and (
            (has_pause and dur <= Config.MAX_CLIP_DURATION) or
            dur >= Config.MAX_CLIP_DURATION
        ):
            text = " ".join(s["text"].strip() for s in buffer).strip()
            clips.append({
                "start": round(start, 2),
                "end": round(seg["end"], 2),
                "duration": round(dur, 2),
                "text": text,
                "segments": buffer.copy()
            })
            buffer = []
            start = None

    print(f"[✓] Generated {len(clips)} clips")
    return clips


# =====================================
#  ANIMATED CAPTIONS
# =====================================

def create_animated_captions(segments: List[Dict], clip_start: float, output_ass: Path):
    """Generate animated captions with pop-in effect - FIXED SYNC."""

    ass_content = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {Config.OUTPUT_WIDTH}",
        f"PlayResY: {Config.OUTPUT_HEIGHT}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{Config.FONT_NAME},{Config.FONT_SIZE},{Config.PRIMARY_COLOR},&H000000FF,{Config.OUTLINE_COLOR},&H00000000,-1,0,0,0,100,100,0,0,1,{Config.OUTLINE_WIDTH},0,{Config.CAPTION_ALIGNMENT},20,20,{Config.CAPTION_MARGIN_V},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
    ]

    caption_events = []

    for seg in segments:
        text = seg["text"].strip()
        if not text:
            continue

        words = text.split()
        if not words:
            continue

        # FIXED: Calculate timing relative to clip start
        seg_start = seg["start"] - clip_start
        seg_end = seg["end"] - clip_start

        # Skip segments outside clip range
        if seg_end < 0 or seg_start < 0:
            continue

        seg_duration = seg_end - seg_start

        if seg_duration <= 0:
            continue

        # Group words
        word_groups = []
        for i in range(0, len(words), Config.MAX_WORDS_PER_CAPTION):
            word_groups.append(words[i:i + Config.MAX_WORDS_PER_CAPTION])

        if not word_groups:
            continue

        time_per_group = seg_duration / len(word_groups)

        for i, group in enumerate(word_groups):
            group_text = " ".join(group)

            # FIXED: Ensure timing is within valid range
            start_time = max(0, seg_start + (i * time_per_group))
            end_time = max(start_time + 0.1, min(seg_end, seg_start + ((i + 1) * time_per_group)))

            start_ass = seconds_to_ass_time(start_time)
            end_ass = seconds_to_ass_time(end_time)

            # Pop-in animation
            animated_text = f"{{\\fad(50,50)\\t(0,100,\\fscx110\\fscy110)\\t(100,200,\\fscx100\\fscy100)}}{group_text}"

            caption_events.append(
                f"Dialogue: 0,{start_ass},{end_ass},Default,,0,0,0,,{animated_text}"
            )

    ass_content.extend(caption_events)
    output_ass.write_text("\n".join(ass_content), encoding="utf-8")


def seconds_to_ass_time(seconds: float) -> str:
    """Convert seconds to ASS time format."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int((seconds % 1) * 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


# =====================================
#  VIDEO EFFECTS
# =====================================

def create_dual_video_filter(use_zoom_top: bool = True) -> str:
    """Create filter for dual video layout with effects."""

    top_filter = [
        f"scale={Config.OUTPUT_WIDTH}:{Config.TOP_HEIGHT}:force_original_aspect_ratio=increase",
        f"crop={Config.OUTPUT_WIDTH}:{Config.TOP_HEIGHT}"
    ]

    if use_zoom_top and Config.USE_ZOOM_TOP:
        top_filter.append(
            f"zoompan=z='min(zoom+{Config.ZOOM_SPEED},1.1)':d=1:s={Config.OUTPUT_WIDTH}x{Config.TOP_HEIGHT}"
        )

    if Config.USE_COLOR_GRADING:
        top_filter.append(f"eq=saturation={Config.SATURATION}:contrast={Config.CONTRAST}")

    top_filter.append("setsar=1[top]")

    bottom_filter = [
        f"scale={Config.OUTPUT_WIDTH}:{Config.BOTTOM_HEIGHT}:force_original_aspect_ratio=increase",
        f"crop={Config.OUTPUT_WIDTH}:{Config.BOTTOM_HEIGHT}"
    ]

    if Config.USE_ZOOM_BOTTOM:
        bottom_filter.append(
            f"zoompan=z='min(zoom+{Config.ZOOM_SPEED},1.05)':d=1:s={Config.OUTPUT_WIDTH}x{Config.BOTTOM_HEIGHT}"
        )

    if Config.USE_COLOR_GRADING:
        bottom_filter.append(f"eq=saturation={Config.SATURATION}:contrast={Config.CONTRAST}")

    bottom_filter.append("setsar=1[bottom]")

    filter_complex = (
        f"[0:v]{','.join(top_filter)};"
        f"[1:v]{','.join(bottom_filter)};"
        "[top][bottom]vstack=inputs=2[v]"
    )

    return filter_complex


# =====================================
#  RENDERING
# =====================================

def get_video_duration(video_path: Path) -> float:
    """Get video duration in seconds."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def render_reaction_clip(
    main_video: Path,
    bottom_video: Path,
    clip_info: Dict,
    index: int,
    output_dir: Path,
    force_rerender: bool = False
) -> Path:
    """Render dual-video clip with captions."""

    output_file = output_dir / f"clip_{index:02d}_reaction.mp4"

    if output_file.exists() and not force_rerender:
        print(f"[→] Skip (exists): {output_file.name}")
        return output_file

    print(f"\n{'='*60}")
    print(f"[→] Rendering clip {index:02d}: {clip_info['duration']}s")
    print(f"{'='*60}")

    temp_main = output_dir / f"temp_clip_{index:02d}_main.mp4"
    temp_bottom = output_dir / f"temp_clip_{index:02d}_bottom.mp4"
    temp_stacked = output_dir / f"temp_clip_{index:02d}_stacked.mp4"
    ass_file = output_dir / f"clip_{index:02d}.ass"

    clip_start = clip_info["start"]
    clip_duration = clip_info["duration"]

    bottom_duration = get_video_duration(bottom_video)
    loops_needed = math.ceil(clip_duration / bottom_duration)

    # Step 1: Cut main video
    if not temp_main.exists():
        print("[1/4] Cutting main video...")
        cmd_main = [
            "ffmpeg", "-y",
            "-ss", str(clip_start),
            "-i", str(main_video),
            "-t", str(clip_duration),
            "-avoid_negative_ts", "make_zero",
            "-c", "copy",
            str(temp_main)
        ]
        subprocess.run(cmd_main, check=True, capture_output=True)
    else:
        print("[1/4] Using existing main cut...")

    # Step 2: Prepare bottom video
    if not temp_bottom.exists():
        print("[2/4] Preparing bottom video...")
        if loops_needed > 1:
            cmd_bottom = [
                "ffmpeg", "-y",
                "-stream_loop", str(loops_needed - 1),
                "-i", str(bottom_video),
                "-t", str(clip_duration),
                "-c", "copy",
                str(temp_bottom)
            ]
        else:
            import random
            max_start = max(0, bottom_duration - clip_duration)
            random_start = random.uniform(0, max_start) if max_start > 0 else 0

            cmd_bottom = [
                "ffmpeg", "-y",
                "-ss", str(random_start),
                "-i", str(bottom_video),
                "-t", str(clip_duration),
                "-c", "copy",
                str(temp_bottom)
            ]

        subprocess.run(cmd_bottom, check=True, capture_output=True)
    else:
        print("[2/4] Using existing bottom cut...")

    # Step 3: Stack videos
    if not temp_stacked.exists():
        print("[3/4] Stacking videos with effects...")
        filter_complex = create_dual_video_filter()

        cmd_stack = [
            "ffmpeg", "-y",
            "-i", str(temp_main),
            "-i", str(temp_bottom),
            "-filter_complex", filter_complex,
            "-map", "[v]",
            "-map", "0:a",
            "-c:v", "libx264",
            "-preset", Config.VIDEO_PRESET,
            "-crf", str(Config.VIDEO_CRF),
            "-c:a", "aac",
            "-b:a", Config.AUDIO_BITRATE,
            str(temp_stacked)
        ]
        subprocess.run(cmd_stack, check=True, capture_output=True)
    else:
        print("[3/4] Using existing stacked video...")

    # Step 4: Burn captions
    print("[4/4] Burning captions...")
    create_animated_captions(clip_info["segments"], clip_start, ass_file)

    # FIXED: Use absolute path for subtitle file to avoid path issues
    ass_absolute = str(ass_file.absolute()).replace('\\', '/')
    vf_caption = f"subtitles='{ass_absolute}':force_style='FontName={Config.FONT_NAME}'"

    cmd_caption = [
        "ffmpeg", "-y",
        "-i", str(temp_stacked),
        "-vf", vf_caption,
        "-c:v", "libx264",
        "-preset", Config.VIDEO_PRESET,
        "-crf", str(Config.VIDEO_CRF),
        "-c:a", "copy",
        "-copyts",  # FIXED: Preserve timestamps for better sync
        str(output_file)
    ]
    subprocess.run(cmd_caption, check=True, capture_output=True)

    # Cleanup
    temp_main.unlink(missing_ok=True)
    temp_bottom.unlink(missing_ok=True)
    temp_stacked.unlink(missing_ok=True)

    print(f"[✓] Done: {output_file.name}")
    return output_file


# =====================================
#  LIBRARY FUNCTION (for API)
# =====================================

def run_reaction_pipeline(
    main_video: Path,
    bottom_video: Path,
    output_dir: Optional[Path] = None,
    min_clip_duration: Optional[int] = None,
    max_clip_duration: Optional[int] = None,
    force_rerender: bool = False  # ADDED THIS
) -> Dict:
    """
    Library version of pipeline for API calls.
    Can override Config.MIN_CLIP_DURATION / Config.MAX_CLIP_DURATION per request.
    """

    if not isinstance(main_video, Path):
        main_video = Path(main_video)
    if not isinstance(bottom_video, Path):
        bottom_video = Path(bottom_video)

    if not main_video.exists():
        raise FileNotFoundError(f"Main video not found: {main_video}")
    if not bottom_video.exists():
        raise FileNotFoundError(f"Bottom video not found: {bottom_video}")

    if output_dir is None:
        output_dir = Path("clips")
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print(" REACTION PIPELINE (LIB MODE)")
    print("=" * 60)
    print(f"Main   : {main_video}")
    print(f"Bottom : {bottom_video}")
    print(f"Output : {output_dir.resolve()}")
    print(f"MinDur : {min_clip_duration}")
    print(f"MaxDur : {max_clip_duration}")
    print(f"Force  : {force_rerender}")
    print("=" * 60)

    # Override Config temporarily
    old_min, old_max = Config.MIN_CLIP_DURATION, Config.MAX_CLIP_DURATION

    if min_clip_duration is not None:
        Config.MIN_CLIP_DURATION = int(min_clip_duration)
    if max_clip_duration is not None:
        Config.MAX_CLIP_DURATION = int(max_clip_duration)

    try:
        # STEP 1: Transcribe
        print("[STEP 1/3] Transcribing main video...")
        transcript_path = transcribe_video(main_video)

        # STEP 2: Split into clips
        print("\n[STEP 2/3] Splitting into clips...")
        clips: List[Dict] = split_into_clips(transcript_path)

        clips_json = main_video.with_name(f"{main_video.stem}_clips.json")
        with open(clips_json, "w", encoding="utf-8") as f:
            json.dump(clips, f, ensure_ascii=False, indent=2)

        # STEP 3: Render clips
        print("\n[STEP 3/3] Rendering reaction clips...")
        rendered: List[Path] = []

        for i, clip_info in enumerate(clips, start=1):
            try:
                output = render_reaction_clip(
                    main_video, bottom_video, clip_info, i, output_dir, force_rerender
                )
                rendered.append(output)
            except Exception as e:
                print(f"[!] Failed to render clip {i}: {e}")

        print("\n[SUMMARY - LIB MODE]")
        print("=" * 60)
        print(f"Total clips (logic) : {len(clips)}")
        print(f"Files rendered      : {len(rendered)}")
        print(f"Location            : {output_dir.absolute()}")
        print("=" * 60)

        clip_summaries = []
        for i, clip_info in enumerate(clips, start=1):
            out_file = output_dir / f"clip_{i:02d}_reaction.mp4"
            clip_summaries.append({
                "index": i,
                "start": clip_info["start"],
                "end": clip_info["end"],
                "duration": clip_info["duration"],
                "text": clip_info["text"],
                "segments": clip_info["segments"],
                "output_file": str(out_file),
                "exists": out_file.exists(),
            })

        summary = {
            "total_clips": len(clips),
            "output_dir": str(output_dir.resolve()),
            "clips": clip_summaries,
        }

    finally:
        # Restore Config
        Config.MIN_CLIP_DURATION, Config.MAX_CLIP_DURATION = old_min, old_max

    return summary


# =====================================
#  MAIN (CLI)
# =====================================

def main():
    if len(sys.argv) < 3:
        print("Usage: python reaction_pipeline.py <main_video> <bottom_video> [--force]")
        print("Example: python reaction_pipeline.py podcast.mp4 gameplay.mp4")
        sys.exit(1)

    main_video = Path(sys.argv[1])
    bottom_video = Path(sys.argv[2])
    force_rerender = "--force" in sys.argv

    if not main_video.exists():
        print(f"[!] Main video not found: {main_video}")
        sys.exit(1)

    if not bottom_video.exists():
        print(f"[!] Bottom video not found: {bottom_video}")
        sys.exit(1)

    output_dir = Path("clips")
    output_dir.mkdir(exist_ok=True)

    try:
        result = run_reaction_pipeline(
            main_video=main_video,
            bottom_video=bottom_video,
            output_dir=output_dir,
            force_rerender=force_rerender
        )

        print(f"\n✓ Complete! {result['total_clips']} clips in {result['output_dir']}")

    except KeyboardInterrupt:
        print("\n[!] Cancelled")
        sys.exit(1)
    except Exception as e:
        print(f"\n[!] Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
