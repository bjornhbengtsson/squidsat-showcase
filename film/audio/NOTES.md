# SquidSat film: sound and music

**Kept for the record.** This describes the first sound pass, for an earlier 140 s cut. It is not the finished film's sound,
which is in the [portfolio repo](https://github.com/bjornhbengtsson/blender-portfolio/tree/main/projects/squidsat-mission/sound).

Rebuild everything: `python3 -I build.py` (about 1 minute on one core; needs numpy, scipy, and `kit/package`).
`python3 -I build.py sfx` builds only the effects and `mix_sfx.wav`; `python3 -I build.py check` re-measures `out/`.

Nobody has listened to this. It was built and checked by measurement and spectrogram only (`tmp/spectrogram.png`,
`tmp/build_log.txt`). Timbre and balance need a human ear before it is called finished.

## Files (out/, 48 kHz, stereo, 24 bit, 140.000 s, sample 0 = film 0:00)

| file | what | LUFS-I | true peak |
|---|---|---|---|
| `mix_full.wav` | music + effects, mastered together | -16.0 | -1.6 dBTP |
| `mix_sfx.wav` | effects alone, mastered on their own | -20.0 | -1.5 dBTP |
| `sfx.wav` | effects stem, at the level it has inside mix_full | -26.1 | -4.8 dBTP |
| `music.wav` | score stem, at the level it has inside mix_full | -15.7 | -2.3 dBTP |

`sfx.wav + music.wav = mix_full.wav` to within 1e-7 (the limiter's gain is applied to both stems).
ffmpeg's ebur128 agrees: mix_full -16.0 LUFS (LRA 20.6 LU), mix_sfx -20.0 LUFS.
45.05 to 46.5 s is digital zero in all four. No DC (22 Hz high-pass), no lone sample steps, last sample zero.
The limiter works on 0.2% of mix_full (at most 1.9 dB, in the last beat before the cut).

## Theme

E flat major, six notes: **G4, B flat4 | E flat5, D5 | B flat4, C5** (degrees 3 5 | 8 7 | 5 6).
Two pickup notes rise to the octave on the downbeat; it leans on the seventh, falls back, and ends open on the sixth.
Only the last statement gets two more notes: **B flat4, then E flat5** (home).

- Assembly (96 BPM, bar lines at 0.1 + 2.5 k, so every board change is a bar line): 3 notes before 7.6 (wood alone),
  4 before 12.6 (glass joins), 4 at 17.6 (one voice hums along), 5 at 22.6, all 6 when the camera pulls back at 27.6.
  Then a descending answer (32.6) and a rising call (37.6).
- 42.8 power on: everyone sings G, B flat. The E flat would land at 45.1; the cut at 45.0 takes it away.
- 63.5, 64.75: G, B flat, quiet. **66.0 (Earth rises): E flat, wide**, D at 68.5 (the antennas spring out at 68.4),
  B flat at 69.75, C at 72.25 (panels seated at 71.9). 48 BPM.
- 119.0 onwards: once more, softer, then B flat at 130.25 and E flat at 132.0, held and left to decay.

Pitches were verified by FFT at each of those times in `music.wav`.
The theme is original. Pemberton's score was used for mood only (voices, breath, glass, wood, hand claps, open chords);
no melody, rhythm or arrangement was taken from it, and I did not have the recordings.

Instruments, all synthesised in build.py: wordless voices (harmonics through vowel formants, plus breath), bowed glass,
soft wooden bars, muted plucks, hand claps, a soft skin drum, and the pad, low horn and tuned air from the earlier film
(`work/fable_v14.py`). No bells, no pings, no four-on-the-floor (the wood pattern is 3+3+2).

## Cues (effects)

| time | what | made of |
|---|---|---|
| 0.1-1.9 | light over the logo | moving filtered air, soft low boom (kit) |
| 2.2, 7.6, 12.6, 17.6, 22.6 | boards arrive | reverse whoosh, deep soft impact, card touch (kit) |
| 3.6-25.1 | parts land, from assembly_events.json | 60 individual seats (kit clicks, latches, light impacts; parts of 8 mm and up, at most one per 35 ms) and 965 synthesised ticks, quieter where many fall together, panned by x |
| 5.0, 10.4, 15.4, 20.4, 25.4 | current on, off 0.3 s before the next board | switch (kit), hum on the music's root note, pulses travelling left-right on the eighth notes |
| 27.6-32.8 | pull back, backplane seats 30.1, five boards slide on | slow whoosh, slowed slider, lock, plastic slides and snaps (kit) |
| 33.4, 34.0, 35.0 | base, rails, plates | deep impacts and locks (kit) + a synthesised low metal plate |
| 36.2-38.5 | wires grow | rising fibrous noise, tiny ticks |
| 39.5 | payloads land | three soft impacts (kit) |
| 40.6, 40.9, 41.7 | hinge, panels, deployable panels | ratchet, latches, heavy soft impacts (kit), low plate |
| 42.8-45.0 | power on | relay (kit), hum on B flat and F that pulses faster, rising air; hard cut |
| 46.5-60.4 | station interior | synthesised air handling and fan tone, very low; closes down 57.1-60.4 |
| 51.3 | deployer release | low-passed latch (kit), sub thump, spring, 2 s of structure-borne slide |
| 60.6-62.6 | 13 stars | short puffs of tuned air, E flat pentatonic, in a large space (times in tmp/sfx_info.json) |
| 62.3-75 | glide | sub-70 Hz presence only |
| 68.4 +0.1 x3 | antennas | four tape-spring wobbles tuned B flat, D, F, B flat, 1.5 s |
| 69.6-71.9 | panels swing and seat | hinge friction, four low latches (kit), thump |
| 77.4 (79.3), 80.4 (82.3) | radio down and back | synthesised packet (two tones, band-limited), fading echoes down; a muffled answer that arrives clear |
| 83.0, 83.3-85.0, 85.2/85.6/86.0 | glass, command pulse, payloads light | tuned air + glass slide (kit); 12 falling soft blips; three low notes E flat, G, B flat |
| 87.8-90.1, 90.4, 91.2 | Luminosity rail and seat, beam out and back | rail friction, two rising spring tones, lock (kit); warm two-note hum, answered a fifth higher |
| 94.5-101, 96.1 | PEEC lattice, ion strike | tiny even grid of ticks; crack + sub thump (+kit impacts), then a thinning crackle and a low beating tone |
| 101-107 | NDANT | G (left) and B flat (right) breathing at 0.55 Hz |
| 107-113, 110.0 | Nextage, particle | 3-against-4 ticks in waves every 1.8 s; one sharp tick |
| 113-116.2 | data up, glass solid at 116.0, last pulse 116.2 | rising grains and tone, soft seal, quieter packet |
| 117.8-127 | station slides away | low rumble passing left to right |

Onsets measured in `sfx.wav` are within 20 ms of the cue list except: beam out / back (+36 ms; they have a 50 ms
attack on purpose) and the command pulse (reads -40 ms because the glass sound from 83.0 is still in the window).

## Sources and licences

- **sfx-brain-kit 1.0.1** (npm), "SFX Kit by Wyzowl". `package.json` says `"license": "CC0-1.0"` and the README says
  "320 studio sound effects (SFX Kit by Wyzowl, CC0)". There is no separate LICENSE file in the package.
  32 of the 320 files are used (listed in `tmp/sfx_info.json`). They are 22.05 kHz mono, resampled to 48 kHz.
- `work/fable_v14.py` (the owner's own code): pad, horn, tuned air, pluck, saw, room reverb, limiter idea.
- Everything else is synthesised in build.py. No other packs were downloaded. No copyrighted recordings.

## Decisions

- Key E flat; hums, antenna springs, payload notes, beams and the NDANT tones are tuned to the chord under them.
- Effects are +12 dB against the music in the mix (`SFX_IN_MIX`): about 2 dB under the music while boards are built,
  leading in the science scenes (music there is only a bed).
- Loudness per section of mix_full (LUFS): boards -22, structure -17, power-on -11, window -41, stars -32,
  Earth -11 (the peak), science -26 to -33, last orbit -14, final chord -17.
- Window: room tone only, plus one held B flat on glass from 49.0 at -52 LUFS (remove the line marked
  "one held B flat" in build_music if not wanted).
- Music is forced to zero from 60.25 to 62.25, so the stars are alone in the dark.
- The end: last chord from 132.0, a fade curve from 136.4, -60 dBFS at 139.0, -83 dBFS at 139.5, exact zero from 139.9.
- Star times and positions, and the board slide (30.2 to 32.5), are now matched to the rendered picture.
- mix_sfx target is -20 LUFS (a choice; the brief gave none).
