# Mix dialogue and nonmusical stems after picture lock

This local FFmpeg post-pass preserves the locked performance and reuses the completed picture without re-encoding video. It is **not** a sound generator, separator, or adjudicator of comedy. Author short effects that support physical contact; leave a quiet reaction quiet. Do not feed reference-show audio, music, a finished film soundtrack, or unlicensed stems into this lane. Provide an original or authorized production dialogue stem, not a WAV already mixed with effects that would be doubled.

## Manifest
Create mix.json next to the local source WAVs. The placeholders below must be replaced by the actual 64-character SHA-256 of each entire WAV at approval. Use `sha256sum <filename>` or PowerShell `Get-FileHash <filename> -Algorithm SHA256` (lowercase hexadecimal).

```json
{
  "version": 1,
  "dialogue": "dialogue.wav",
  "dialogue_sha256": "<locked narration WAV SHA-256>",
  "stems": [
    {"kind": "foley", "file": "handle-friction.wav", "sha256": "<stem WAV SHA-256>", "at": 3.91, "gain_db": -10,
     "rights": "Original handle friction recorded by the episode's Foley artist"}
  ]
}
```

- Local relative files only. **at** is measured seconds from the untrimmed master start. Original stem gain is relative in dB; no boost. Stem must end by the dialogue end. Zero or up to sixteen mono/stereo, 8–192 kHz, integer PCM WAVs of kind **foley** or **ambience**, short projects up to ten minutes. Rights notes are human assertions, not a license scanner.
- Dialogue is a continuous unchanged source file; only the *delivery copy* is mixed/resampled. Do not edit or re-lock narration to fit Foley. A 48 kHz stereo, 24-bit delivery is generated; left/right dialogue is preserved. Nonmusical stems duck under a dialogue-energy sidechain (12 ms attack/180 ms release); the intent is clarity, not detection of characters. Common limitations: breath noise can trigger ducking; a quiet punchline may not duck enough. Audition at normal and phone volumes.
- An optional manifest-level `"master_gain_db": 5.5` (−12 to +12 dB, default 0) trims the *summed delivery bus* before its limiter. This does not change the original narrator, individual pauses, lock, duration, shot timing or relative Foley mix. Use the printed post-AAC meter to choose a sensible level; do not assume that a gain value meets any platform target. Retain earlier bounces.
- A ceiling limiter guards the final mix; FFmpeg loudnorm measurement reports integrated LUFS and true peak on the rendered lossless WAV and optionally on the decoded AAC separately. Audio is **measured**, *not normalized to a promised platform loudness*. True peak over −1 dBTP fails the export; a very short or quiet file may not yield meaningful integrated loudness. If analysis fails, reduce stem gains or supply a separately mastered original take instead of bypassing the gate. One visual track is preserved; prior dialogue tracks are explicitly replaced by the new mix. Optional MP4 subtitles are copied, metadata/secondary audio not carried over. Original input files are never modified.

```sh
python scripts/studio_mix.py episode/mix.json --out-dir episode/mix-take1 --video episode/picture-lock.mp4
```

Omit `--video` for an audio-only audition. The output directory **must be new**. You get `mix.wav`, `mix-receipt.json`, and if requested `mixed.mp4`. Check the receipt's two meters as applicable and the SHA-256 of the unchanged compressed video payload, then listen. An original/compliant stem and mathematically successful mux say nothing about whether that sound makes the joke better. Confirm listener and character dialogue is intelligible and whether room tone, spatial focus or intentional silence changes actually work. No automatic naturalness approval.
