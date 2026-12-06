# Manual Assets Directory — ARGUS Demo Video

Place team-recorded assets here before running `python3 submission/demo-video/assemble_video.py`:

1. **`voiceover.m4a` (or `.wav` / `.mp3`):** Human voiceover recorded from `DEMO_VIDEO_SCRIPT.md` (MacBook mic / QuickTime Audio Recording).
2. **`smartphone_prop.mp4` (optional `.mov` / `.mp4`):** Smartphone footage of `data/manual_test_kit/ARGUS_PHYSICAL_TEST_KIT.pdf` props being photographed and uploaded.
3. **`extra_photos/` (optional):** Any additional physical prop photographs.

When `voiceover.*` is present, `assemble_video.py` muxes AAC audio and outputs `ARGUS_KAYA_AI_DEMO_FINAL.mp4`. Without `voiceover.*`, it generates a silent subtitle-ready rough cut `ARGUS_DEMO_ROUGH_CUT.mp4`.
