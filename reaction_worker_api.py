from fastapi import FastAPI
from pydantic import BaseModel
from pathlib import Path
import time
import uuid
import subprocess
import os
import json
import shutil

from reaction_pipeline import run_reaction_pipeline

app = FastAPI()

DATA_ROOT = Path("/data")


def run(cmd: str):
    """Run shell command with simple logging."""
    print(">>", cmd, flush=True)
    subprocess.check_call(cmd, shell=True)


def is_url(value: str) -> bool:
    return value.startswith("http://") or value.startswith("https://")


def prepare_video_source(source: str, dst_path: Path) -> Path:
    """
    If source is URL -> download with yt-dlp to dst_path.
    If source is local path:
      - resolve relative to DATA_ROOT
      - copy to dst_path (unless already same)
    """
    dst_path.parent.mkdir(parents=True, exist_ok=True)

    if is_url(source):
        run(
            f'yt-dlp -f "bestvideo[height<=1080]+bestaudio/best" '
            f'--merge-output-format mp4 '
            f'-o "{dst_path}" "{source}"'
        )
        return dst_path

    # Local file
    src_path = Path(source)
    if not src_path.is_absolute():
        src_path = DATA_ROOT / source.lstrip("/")

    if not src_path.exists():
        raise FileNotFoundError(f"Local video not found: {src_path}")

    if src_path.resolve() != dst_path.resolve():
        shutil.copy2(src_path, dst_path)

    return dst_path


class ClipRequest(BaseModel):
    main_video: str        # YouTube URL or local path
    bottom_video: str      # YouTube URL or local path
    min_duration: int = 20
    max_duration: int = 40


class ClipResponse(BaseModel):
    session_id: str
    source_main: str
    source_bottom: str
    work_dir: str
    total_clips: int
    output_dir: str
    clips: list[dict]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/clip", response_model=ClipResponse)
def clip(req: ClipRequest):
    # 1) Session & work directory
    session_id = time.strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
    base_dir = DATA_ROOT / "reaction" / session_id
    clips_dir = base_dir / "clips"

    base_dir.mkdir(parents=True, exist_ok=True)
    clips_dir.mkdir(exist_ok=True)

    # 2) Prepare main & bottom video (URL or local)
    main_video = prepare_video_source(req.main_video, base_dir / "main.mp4")
    bottom_video = prepare_video_source(req.bottom_video, base_dir / "bottom.mp4")

    # 3) Change to work directory
    cwd = os.getcwd()
    os.chdir(base_dir)

    try:
        # FIXED: Call with correct signature
        summary = run_reaction_pipeline(
            main_video=main_video,
            bottom_video=bottom_video,
            output_dir=clips_dir,
            min_clip_duration=int(req.min_duration),  # FIXED
            max_clip_duration=int(req.max_duration),  # FIXED
            force_rerender=False  # FIXED
        )
    finally:
        os.chdir(cwd)

    # 4) Create summary and save to file
    summary_obj = {
        "session_id": session_id,
        "source_main": req.main_video,
        "source_bottom": req.bottom_video,
        "work_dir": str(base_dir),
        "total_clips": summary["total_clips"],
        "output_dir": summary["output_dir"],
        "clips": summary["clips"],
    }

    outputs_dir = base_dir / "outputs"
    outputs_dir.mkdir(exist_ok=True)
    json_path = outputs_dir / "clips_summary.json"
    json_path.write_text(
        json.dumps(summary_obj, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return summary_obj
