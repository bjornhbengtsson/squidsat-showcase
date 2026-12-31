# Sound for the locked SquidSat film: handoff

**Done.** The soundtrack this handoff asked for is finished and lives in the
[portfolio repo](https://github.com/bjornhbengtsson/blender-portfolio/tree/main/projects/squidsat-mission/sound). What changed since it was written:

- The delivered mix is 175.0 s, not 172.8 s: the film rests 2.2 s longer on the lab's logo at the start, so every time
  below is 2.2 s later in the finished film.
- The picture is now version 2 (team review, 30 December 2026; see `../PICTURE_LOCK.md`). No time moved. On screen,
  Luminosity is now "Project Pylons Wings", NDANT is "MPA (Miniature Patch Antenna)" and Nextage is "LATCH".
  In the MPA shot the field no longer swaps ends; the patch's slots glow instead.

Goal: music, sound effects and ambience for the finished picture. The picture is locked and must not change.

- Length 2:52.8 = 172.800 s = 5,184 frames, 30 fps non-drop. At 48 kHz that is exactly 8,294,400 samples.
- Working picture: `squidsat_sound_reference.mp4` (small, silent, timecode in the corner). Final picture: `squidsat_film_1_picture_only.mp4`.
- Landing times of all 1,025 parts, plus rails, plates, payloads, hinges, panels and wires: `work/locked_events.json`, made by `locked_events.py`.

## Do not trust the old timings

`build.py`, `NOTES.md` and `work/assembly_events.json` were made for the first 140 s cut. Reuse the instruments and helpers, never their cue times.
The assembly was re-timed, so it is not a fixed offset. `DUR`, the buffers and the fades in `build.py` are also set for 140 s.
`build.py` needs the npm package `sfx-brain-kit` 1.0.1 (CC0) unpacked at `kit/package` (`npm pack sfx-brain-kit@1.0.1`).

## What Bjorn asked for

- Assembly: immersive mechanical and electrical sound; the music builds with it. Nothing hurried.
- A sharp cut to silence at the cut to black.
- Deployment: majestic, growing out of silence.
- Radio: one pulse out, one faint pulse back. Subtle.
- Final orbit: awe and hope, with room to breathe before the fade.
- Original music. Mood references are from the *Project Hail Mary* score (links in `../AUDIO_NOTES.md`): voices, glass, wood, hand claps, open chords.
  They are copyrighted, so never copy a melody or put the recordings in the film or this repo.
- "Luminosity" is the payload's full name.

## Cues (film seconds)

| Time | Picture | Sound idea |
|---|---|---|
| 0.0 | SDSL logo on a bare board; light sweeps over it | low air, soft swell |
| 2.2-5.0 | Battery parts land | ticks from locked_events.json; larger parts heavier; pan by `pan` |
| 5.0-10.7 | Battery title, current pulses | soft switch, warm hum, pulses along the traces |
| 11.0-13.8 / 13.8-19.5 | EPS parts / title and current | as above |
| 19.8-22.6 / 22.6-28.3 | OBC parts / title and current | as above |
| 28.6-31.4 / 31.4-37.1 | CONN parts / title and current | as above |
| 37.4-40.2 / 40.2-45.9 | DANT parts / title and current | as above, fullest |
| 46.2-50.2 | Long pull-back shows all the boards | music opens up |
| 50.2-54.2 | Boards slide into one stack | slides, soft locks |
| 54.3-65.1 | 35 wires climb without stopping | one fibrous rise |
| 59.0 / 59.7 | Base seats / rails seat | deep metal |
| 60.3-61.2 | Payloads and cross plates seat | solid, separate seats |
| 63.2-63.8 / 63.6-64.2 / 64.9-65.5 | Hinges / body panels / deployable panels close | latches, light panels, final locks |
| 66.6-71.2 | Hero shot, light across the solar cells | the assembly's peak |
| 71.2-72.8 | **Cut to black** | digital silence; let nothing ring over the cut |
| 72.8 | Space station footage fades up, seen through a window | quiet station room tone |
| 76.9 / 77.5 | Pod door glints / satellite clears the pod | muffled latch, spring, slide |
| 78.0-85.7 | Handheld pan follows the tumble; behind the window frame at about 83 | very little |
| 85.7-86.8 | Sinks to full black | room tone closes down |
| 87.0-89.0 | Stars appear one by one | a few soft tones |
| 89.9 | Satellite glides in, then Earth rises | first majestic swell |
| 94.6 | Four antennas snap out, quiver about 2 s | springy wobble, low and soft |
| 97.2 / 97.7 | Panels swing open / hit their stops, body kicks | hinge, four soft stops |
| 103.6 | Radio pulse leaves for Earth | one quiet packet |
| 106.6-108.5 | One faint pulse comes back | fainter, arrives clear |
| 108.8-110.0 | Satellite turns to glass | tuned air |
| 114.5 | Zoom through to Luminosity | soft whoosh |
| 114.8-117.1 / 117.1 / 118.2 | Board slides on springs / beam crosses / beam returns | rail and springs / hum / answered higher |
| 122.8 / 124.4 | Zoom to PEEC / radiation strike in a crystal | crack, thinning crackle |
| 130.6 | Zoom to NDANT; its field swaps ends about once a second | slow left-right breathing |
| 138.1 / 141.1 | Zoom to Nextage / particle hits, chip keeps running | patterns that do not falter |
| 145.6 | Zoom back out to the glass satellite | rising grains |
| 147.9-149.1 / 148.8 | Dissolve to orbit / last pulse to Earth | quiet packet |
| 150.4 | Final orbit begins, Earth sinks away | the theme, wide: awe and hope |
| 164.6 | Camera settles, satellite alone in the stars | last chord, long decay |
| 169.0-172.6 | Fade to black | fade with it; true silence at the end |

A few of these are read from the picture to about a tenth of a second. Check each one against the video before fine sync.

## Existing theme (free to keep or replace)

E flat major: G4, B flat4, E flat5, D5, B flat4, C5. Original, written for this film; details in `NOTES.md`.

## Deliver

- `mix_full.wav`, `music.wav`, `sfx.wav`: 48 kHz, 24-bit stereo, exactly 172.800 s, starting at 0. The two stems should sum to the mix.
- About -16 LUFS integrated, true peak at or below -1.5 dBTP.
- The film with sound: copy the picture, never re-encode it.
  `ffmpeg -i squidsat_film_1_picture_only.mp4 -i mix_full.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -movflags +faststart squidsat_film_with_sound.mp4`
