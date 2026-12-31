# Audio notes

**Kept for the record.** These notes are from the first sound pass, for an earlier 140 s cut: the times below are not the
finished film's. The finished soundtrack was made later, against the locked 172.8 s picture, and lives in the
[portfolio repo](https://github.com/bjornhbengtsson/blender-portfolio/tree/main/projects/squidsat-mission/sound).

The first pass is built by `audio/build.py`; cues and levels are in `audio/NOTES.md`. The build needs `sfx-brain-kit`
1.0.1 from npm unpacked in `audio/kit`. It was checked by measurement only, so timbre and balance still need a listen.

## References (Bjorn's picks)

For mood only. This is commercial music, so it can't be used in the film or added to this repo. The score will be original.

The YouTube links are track numbers in one playlist. The titles below come from matching those numbers to the 38-track
*Project Hail Mary* score by Daniel Pemberton. Only the one marked confirmed has been checked against its video.

| Use | Playlist no. | Probable title | Link |
|---|---|---|---|
| In space | 15 | Barrier Language | https://www.youtube.com/watch?v=uvbbGzMMjUU |
| In space | 17 | Connection | https://www.youtube.com/watch?v=x-bmTG-9f2Y |
| Assembly and science | 18 | Clock Numbers | https://www.youtube.com/watch?v=eSw1KTtEUFU |
| Assembly and science | 19 | Learning To Communicate | https://www.youtube.com/watch?v=MwUuS1TuYmU |
| Assembly and science | 20 | Finding Rocky Voice | https://www.youtube.com/watch?v=3A97rv-b69w |
| Favourite overall | none | Tau Amoeba (confirmed) | https://youtu.be/Mgok3J01wJk |
| Favourite overall | 34 | Amaze Amaze Amaze (Fist My Bump) | https://www.youtube.com/watch?v=SZ-HS04eC6c |

## Shape already agreed

- Music builds through the assembly, fades, then cuts to silence at the blackout (0:45).
- The deployment is majestic, from silence.
- The final orbit (1:58 to 2:20) should carry awe and hope, with room to sit before the fade to black.

## Sound effects

- SFX Kit by Wyzowl, npm package `sfx-brain-kit` 1.0.1, licence CC0-1.0: 320 recordings, the same kit as the Mahony film.
  Good for parts landing, clicks, camera moves and low impacts.
- Reusable from the Mahony repo: the synthesis code in `sound/fable_v14.py` (low horn, pads, drone, pulses, room reverb).
- Synthesised for now, real recordings would be better: room tone and hum for the electrical shots, spring and burn-wire releases, real spacecraft radio recordings.
