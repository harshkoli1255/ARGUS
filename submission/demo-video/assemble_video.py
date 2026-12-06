"""Reproducible FFmpeg assembly script for ARGUS_DEMO_ROUGH_CUT.mp4 (and final MP4 with voiceover)."""

import subprocess
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
CLIPS = BASE / "clips"
SLIDES_PREV = BASE.parent / "pitch-deck" / "previews"
MANUAL = BASE / "manual-assets"


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def img_to_seg(img: Path, out: Path, secs: float) -> None:
    run([
        "ffmpeg", "-y", "-loop", "1", "-i", str(img), "-t", str(secs),
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=#F8F9FC,format=yuv420p",
        "-r", "25", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-an", str(out),
    ])


def webm_to_seg(src: Path, out: Path) -> None:
    run([
        "ffmpeg", "-y", "-i", str(src),
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=#F8F9FC,format=yuv420p",
        "-r", "25", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-an", str(out),
    ])


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tp = Path(tmp)
        segs: list[Path] = []

        # 1. Opening Title + Context Gap (Concept C slides)
        for idx, (sname, dur) in enumerate([("slide_01.png", 6.0), ("slide_02.png", 12.0)], start=1):
            sout = tp / f"{idx:02d}_{Path(sname).stem}.mp4"
            img_to_seg(SLIDES_PREV / sname, sout, dur)
            segs.append(sout)

        # 2. Live UI Clips (native 1280x720) + MCP terminal
        for idx, cname in enumerate([
            "clip_01_command_center.webm",
            "clip_02_flagship_mismatch.webm",
            "clip_03_site_and_evidence.webm",
            "clip_04_adaptive_resume.webm",
            "clip_05_mcp_terminal.webm",
            "clip_05_eval_and_mcp.webm",
        ], start=3):
            cpath = CLIPS / cname
            if cpath.exists():
                sout = tp / f"{idx:02d}_{cpath.stem}.mp4"
                webm_to_seg(cpath, sout)
                segs.append(sout)

        # 3. Comparative Benchmark, Measured Intelligence & Closing (Concept C slides)
        for idx, (sname, dur) in enumerate([
            ("slide_05.png", 10.0),
            ("slide_08.png", 10.0),
            ("slide_10.png", 8.0),
        ], start=9):
            sout = tp / f"{idx:02d}_{Path(sname).stem}.mp4"
            img_to_seg(SLIDES_PREV / sname, sout, dur)
            segs.append(sout)

        concat_txt = tp / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p}'" for p in segs), encoding="utf-8")

        rough_cut = BASE / "ARGUS_DEMO_ROUGH_CUT.mp4"
        run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c", "copy", "-movflags", "+faststart", str(rough_cut),
        ])
        print(f"Assembled rough cut: {rough_cut}")

        # Optional human voiceover muxing -> ARGUS_KAYA_AI_DEMO_FINAL.mp4
        voice = next((p for p in MANUAL.glob("voiceover.*") if p.suffix.lower() in {".m4a", ".wav", ".mp3"}), None)
        if voice:
            final_mp4 = BASE / "ARGUS_KAYA_AI_DEMO_FINAL.mp4"
            run([
                "ffmpeg", "-y", "-i", str(rough_cut), "-i", str(voice),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", str(final_mp4),
            ])
            print(f"Assembled final video with voiceover: {final_mp4}")


if __name__ == "__main__":
    main()
