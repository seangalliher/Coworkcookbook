# The film: shots.json, visual standards, review

`scripts/film.py` renders 2560x1440 at 30 fps from `P/shots.json` (example: `shots.json` in `assets/templates.json`, written by `new_project.py`).
Captures (1024x768) are privacy-masked, then upscaled once into sharpened 3x masters, so text stays
legible even at a 3x zoom. The app sits in a framed window with a neutral title (no URL bar).

## Timeline
- `end`: total length (usually `"@close.0.e+2.5"`).
- Each shot: `kind` = `title` | `chapter` | `screen` | `end`; `start` (first shot only) and `end`.
- Times: number = seconds from the shot start; `"@turn.k"` = start of phrase k of a script turn,
  `"@turn.k.e"` = its end, with `+/-offset`. Anchoring to phrases keeps picture and voice in sync.
- Cards: `a` (kicker or chapter number), `b` (headline), `c` (sub-line).
- Screen shot keys (coordinates in SOURCE px):
  - `states`: `[{"t", "img"}]` — the real capture shown from time t (4-frame dissolve between).
  - `camera`: `[{"t", "view": "full" | [x0,y0,x1,y1], "dur"}]` — start full, zoom to a region,
    pull back to full before the next region far away. Zooms fill the frame width (max 3x).
  - `cursor`: glide targets `{"t","x","y"}` (0.9 s eased arc into each point).
  - `clicks`: `{"t","x","y"}` amber ring + dot at the REAL control, the moment the state changes.
  - `highlights`: `{"t0","t1","box"}` amber outline on what the narration names.
  - `labels`: action chip in the left panel ("Click · Save", "Type · a question").
  - `chapter`: `{num, kicker, headline, body}` left panel, visible at full view, fades when zoomed.
- `window_title`: e.g. `"Dynamics 365 Sales  ·  Demo environment"`.

## Visual standards (check every one in the stills)
- Full product screen first; zoom for effect; pull back. Never open a beat already zoomed.
- A click ring for every on-camera click, at the control's real position, timed to the state change.
- Sharp, legible text at 1440p: capture at 100% browser zoom (or 110-125% for dense pages); never
  upscale a capture twice; recapture anything blurry.
- Mask (`P/masks.json`): avatars and sign-in names, email addresses,
  URLs, tenant/org names and ids, diagnostics/session ids, internal notes, real people's names.
  `_all` applies to every capture. Check masks at every zoom level used.
- Time compression is labelled honestly: a chapter line or chip "Waiting time shortened".
- Cards: title (product, story, what you'll see), one per chapter, end card with
  "Recorded in a demo environment with fictional data".
- Deck theme: put the user's slide image in `P/theme/` and set `theme.json`
  `"card_background": "theme/slide.png"` (+ `"card_dim": 0.35` if text needs contrast); match
  `accent` to the deck. Use only the user's own deck/brand assets.

## Review loop (gate before rendering)
```bash
python3 $SKILL/scripts/film.py --project P --sheet                 # P/stills/sheet.png
python3 $SKILL/scripts/film.py --project P --stills 12.5,40.2,77   # zooms, click rings, captions
```
View the images. Fix timing, boxes, masks; repeat. Then render as an async background command:
```bash
python3 $SKILL/scripts/film.py --project P --render P/render/video.mp4 --segments 8
```
About 3-8 fps; rerun the same command after an interruption (finished segments are kept; delete a
segment file to re-render it). Encoder: libx264 when available, else libopenh264 with a QP cap (a
plain bitrate target blurs UI text).


# Narration, music and captions

## Script (P/script.json, template written by new_project.py)
- Natural and conversational, like an SE showing a colleague: "Let's open it", not "Leverage".
- Every claim is visible on screen in a capture. No numbers, outcomes or capabilities the
  environment didn't show. Say "demo environment" and "fictional data" once (title or end).
- **One sentence per turn**: host-PodcastGenerate leaves a clean ~0.5 s gap between turns, which
  makes alignment reliable. Split long sentences at commas into phrases (timing anchors).
- `speak` = what the voice says (numbers and symbols written out), `caption` = display form.
- Budget about 2.6-3 words per second of finished video (a 3-minute video ≈ 450-520 words).
- Cut any sentence whose subject isn't on screen (e.g. a wait step you didn't film).

## Voice (host-PodcastGenerate)
`audio.py turns --project P` prints the call. Use `format: "single_host"`, every turn speaker
`"host"`, `voice_host` = a standard Azure neural voice (default `en-US-EmmaMultilingualNeural`;
`en-US-AndrewMultilingualNeural` male). HD / DragonHD / MAI voices are rejected. Natural speed —
never speed up the voice; adjust pauses or the script instead. Limits: about 18,000 characters and
295 s of audio per call; longer → `--chunk-seconds 240` and `audio.py join`.
The MP3 and transcript save to the user's output folder; decode from `output/<stem>.mp3`.

```bash
python3 $SKILL/scripts/audio.py decode output/<stem>.mp3 P/audio/narration_src.wav
python3 $SKILL/scripts/audio.py voice  P/audio/narration_src.wav --expect female
python3 $SKILL/scripts/audio.py align  --project P      # segments must equal phrases; fix script, never force
python3 $SKILL/scripts/audio.py pace   --project P      # -> narration_timed.wav + phrases.json
python3 $SKILL/scripts/audio.py master --project P      # -14 LUFS, true peak <= -1.5 dBTP
```

## Optional music bed (original, synthesized in code)
```bash
python3 $SKILL/scripts/mix.py music <duration_s> P/audio/music_bed.wav
python3 $SKILL/scripts/mix.py mix --project P                # ~20 LU under the voice, ducked; prints mix loudness
```
Mux `narration_music_mix.wav` instead of `narration_master.wav`. Mix must stay -14 LUFS (±0.5) and
≤ -1.5 dBTP; never use third-party music.

## Captions
```bash
python3 $SKILL/scripts/captions_split.py P     # SRT in deliver/ + P/cues.json (burned in by film.py)
```
At most 2 lines × 42 characters; long sentences split at commas on real pauses. Burned-in and SRT
use the same text and timing (`captions_split.py P --from-srt <file.srt>` turns an edited SRT back into cues.json).


# Verify, package, deliver, report

## Mux and verify (gate: verify PASS)
```bash
python3 $SKILL/scripts/film.py --project P --stills 5,40,90,150 --ref P/stills/ref
python3 $SKILL/scripts/video.py mux --video P/render/video.mp4 --audio P/audio/narration_master.wav \
        --out "P/deliver/<Title> (1440p).mp4"          # or narration_music_mix.wav
python3 $SKILL/scripts/verify.py "P/deliver/<Title> (1440p).mp4" --ref P/stills/ref --loudness -14
/opt/venv/bin/ffmpeg -v error -i "P/deliver/<Title> (1440p).mp4" -f null -   # full decode: no output = clean
```
Verify checks faststart, no edit lists, H.264 High 2560x1440 30 fps, BT.709, frame count, AAC
48 kHz stereo, A/V length, bitrate, PSNR ≥ 35 dB vs direct renders, loudness and true peak.
Then extract and VIEW sampled frames from the MP4 (a zoom, a click ring, a caption, a card):
`ffmpeg -ss 40 -i file.mp4 -frames:v 1 /tmp/f40.png`. Fix and re-render anything wrong.

**Silent MP4 for live talk-over:** render with `--no-captions` if the presenter will speak, mux
with a silent WAV of the same length (`ffmpeg -f lavfi -i anullsrc=r=48000:cl=stereo -t <s>`),
verify without `--loudness`.

## Thumbnail and presenter notes
```bash
python3 $SKILL/scripts/film.py --project P --thumbnail "P/deliver/<Title> - Thumbnail.jpg" --kicker "<Product>" --title "<Story>" --lines "<beats>" \
   --card captures/<a>.webp:x0,y0,x1,y1 [--card ...:outline=...]
```
`<Title> - Presenter Notes.md` (start from `P/PRESENTER-NOTES.md`): per chapter, the timestamp,
what's on screen, the talking point, what is real vs. prepared, and the environment changes made
(no IDs, no URLs).

**AI-voice disclosure (every narrated video).** The narration is synthetic, so say so wherever the
video goes:
- **End card:** film.py draws a small "Narrated with an AI voice" line, bottom right, on every
  `end` card by default. Keep it. `shots.json` `"ai_voice_disclosure": false` (top level or on the
  end card) turns it off, only for a silent talk-over render with no AI voice; a string rewords it.
  shots.json files without the key get the line automatically. Check it in `--stills` at the end card.
- **Presenter notes:** keep the first line "Narrated with an AI voice." from the template.
- **Posting description:** any description or post text you draft for the video ends with
  "Narrated with an AI voice." (the template has a ready paragraph).

## Package (always) and publish
Standalone MP4/JPG uploads can be altered by delivery (extra boxes, edit lists) and then fail
verify. ALWAYS ship a stored ZIP and byte-check it:
```bash
python3 $SKILL/scripts/package.py zip --out "P/deliver/<Title> - Video package.zip" \
   "P/deliver/<Title> (1440p).mp4" "P/deliver/<Title> - Captions.srt" \
   "P/deliver/<Title> - Thumbnail.jpg" "P/deliver/<Title> - Presenter Notes.md"
python3 $SKILL/scripts/package.py check "P/deliver/<Title> - Video package.zip" --master "P/deliver/<Title> (1440p).mp4"
```
Publish each file with **host-CopyArtifact** (`surface="output"`, `source="working/<slug>/deliver/<file>"`,
`destination="<file>"`) and confirm `ok: true` and the destination path for each. `output/` is
read-only to the shell. Tell the user to play the copy inside the ZIP.

## Optional: click-through scene player
See `scripts/player.py` docstring: clean render → `player.py suggest` → edit `scenes.json`
(say/look notes) → `player.py build` → `node scripts/player_check.cjs P/player` (headless Chromium:
offline load, every clip, arrows, F full screen, CC, no network, no errors) → `package.py zip --dir
P/player` → CopyArtifact. Open index.html; F = full-screen video; Esc exits.

## Report (reply to the user — a short summary, not a log)
- Delivered files (exact names), which to open (the ZIP copy), duration, voice, and that the end
  card and notes disclose the AI voice.
- Measured checks: verify PASS, loudness / true peak, frames, PSNR min, caption count, ZIP byte match.
- Environment changes made (record, field, value, how verified) and anything left behind
  (e.g. agent workspaces created by dry runs).
- What was left out and why (feature errors, licensing), and anything unverified.


# Troubleshooting (lessons from real builds)

| Symptom | Cause | Fix |
|---|---|---|
| Browser calls start failing for every action | Per-turn failed-action budget used up (about 20 in observed use; not a documented limit) | Stop, update STATE.md, ask the user to send "continue" |
| "Screenshot withheld: sensitive field redaction unavailable" | Screenshot taken while an input has focus | Press Tab / click a neutral area, then screenshot |
| `dom_click` "no visible bounds" | Hidden checkbox input | Click the row/label by coordinates |
| Stale node id | Page re-rendered | `get_dom` again before clicking |
| Work list / home screen empty | Feature fills from configuration (e.g. sequences) | Prepare data (environment-and-capture.md §3) and read back |
| Dashboard charts blank | Required fields empty (close dates, probabilities) | Fill them with plausible fictional values, read back |
| AI agent errors (auth, expired connection, licence) | Environment configuration | Report cause + admin fix; leave it out; never fake output |
| Alignment: segments ≠ phrases | Multi-sentence turns, merged pauses | One sentence per turn; split/merge phrases; rerun align |
| Voice rejected | HD / DragonHD / MAI voice | Use a standard neural voice (EmmaMultilingual, AndrewMultilingual) |
| Blurry UI text in video | Capture upscaled twice, bitrate-limited encoder | Recapture at 100-125% zoom; keep film.py masters; QP-capped encoder |
| Mask misses at zoom | Box too tight / wrong capture key | Add padding; check `--stills` at each zoom |
| Output MP4 fails verify but the master passed | Delivery altered the standalone upload | Use the stored ZIP; `package.py check` proves the ZIP copy is identical |
| CopyArtifact "source not visible yet" | Upload still syncing | Wait a few seconds, reissue once |
