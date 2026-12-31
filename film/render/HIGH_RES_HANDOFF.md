# Handoff: high resolution render of SquidSat Mission

Written 31 December 2026 for whoever renders the film on a machine with an NVIDIA RTX card.
The 720p30 film (version 2, with the team's review changes) is finished: https://youtu.be/N4NNtDfrl2c.
The team's reviewer suggested 1440p60 with more samples. That was not practical on the laptop the film was made on
(no RTX card: about 43 s per frame at 1080p with 16 samples, on the CPU).

## The one rule

The picture is locked (`film/PICTURE_LOCK.md`): 172.8 s, and every cut, landing and movement stays at the same time.
The finished soundtrack is made against it. Change the size, frame rate and samples only. Do not edit any time in
`film/scene`, `film/release` or `film/render/cut.py`. At 60 fps the scripts only add frames in between.

## What you need

- This branch, `team-review-picture` (or `main` once it is merged). A sparse clone with `film`, `docs`,
  `electrical/battery` and `mechanical/bus` is enough.
- Blender 5.3 or newer.
- Python 3 with `pip install numpy pillow opencv-python-headless imageio-ffmpeg`.
- `squidsat_film_1_picture_only.mp4`, the first release's picture (1280x720, 30 fps, 5,184 frames). The release shot
  (1:12.8 to 1:26.8) is footage and is lifted from it, because its working files are not in the repo. Ask Bjorn for the file.

## Settings

Everything is set by environment variables read in `settings.py`:

| Variable | First release | Suggested for high resolution |
|---|---|---|
| `SQUID_OUT` | frames folder | a folder with room (see disk below) |
| `SQUID_W` | 1280 | 2560 (1440p) or 1920 (1080p) |
| `SQUID_FPS` | 30 | 60 (or 30 to halve the time) |
| `SQUID_PCT` | 70 | 100, so the 3D is rendered at full size instead of scaled up |
| `SQUID_SAMPLES` | 8 | 32 to 64 |
| `SQUID_ONLY` | not set | `a-b,c-d` in film frames at `SQUID_FPS`, for tests and re-renders |
| `SQUID_CPU` | not set | set to 1 to force the CPU |

## Steps

Run from `film/render`. Every step can be stopped and run again: finished frames are skipped.

```
export SQUID_OUT=/path/with/room SQUID_W=2560 SQUID_FPS=60 SQUID_PCT=100 SQUID_SAMPLES=32
python release_from_film.py /path/to/squidsat_film_1_picture_only.mp4
blender -b -P assembly.py      # film 0:00 to 1:11.2, the long one
blender -b -P orbit.py         # deployment and orbit
blender -b -P sci.py           # the four payload shots and the last orbit
python cut.py /path/to/squidsat_film_2_1440p60_picture_only.mp4
```

Each Blender step prints `ALLDONE` at the end. `cut.py` prints `missing 0 []` when every frame was there.

Before the full render, do this test and look at the stills. It takes a few frames from each section, including every
shot the team asked to change:

```
export SQUID_ONLY=570-570,3360-3360,7080-7080,8070-8070,8490-8490
blender -b -P assembly.py; blender -b -P orbit.py; blender -b -P sci.py
python cut.py test_%05d.png 570,571 3360,3361 7080,7081 8070,8071 8490,8491
unset SQUID_ONLY
```

(Those numbers are for 60 fps. At 30 fps halve them.) Time one frame from each section and multiply: the film is
10,368 frames at 60 fps, 5,184 at 30, less the 420 release frames (840 at 60 fps), which are not rendered.

## What has and has not been tested

- Tested: the whole pipeline at 1280 wide, 30 fps, 70 %, 8 samples (that is film version 2). Single frames at 1920 wide,
  100 %, 16 samples rendered correctly.
- Not tested: a 60 fps run from start to finish, and `cut.py` at any width other than 1280. The code is written for both,
  so run the test above first.
- Not tested: the GPU. `settings.py` picks an NVIDIA card (OptiX, then CUDA) and prints `GPU OPTIX <name>` when it does.
  On the laptop it printed `no NVIDIA card found` and rendered on the CPU as before. Check for the `GPU` line.
- The denoiser is on. With an RTX card and more samples the result may be a little cleaner than the first release, not
  different in look.

## Known limits

- The release shot stays 720p30 footage. `cut.py` scales it up, and at 60 fps shows each of its frames twice.
- Disk: the 720p30 frames took about 0.5 GB as JPEGs. Expect roughly 10 to 15 GB at 1440p60.
- The battery's second row of cells sits about 1 cm into the base plate, because the CAD has no room for it. It is hidden
  from every camera in the film. Do not move a camera to fix a framing without checking this.

## Check the result

The new file must be 172.80 s, with `SQUID_FPS` x 172.8 frames. Compare it with `squidsat_film_2_picture_only.mp4`:
the black runs (0:00 to 0:00.3, 1:11.2 to 1:12.9, 1:26.2 to 1:31.6, from 2:39.8) and every cut must be at the same times.

## Sound and the end card

Sound lives in https://github.com/bjornhbengtsson/blender-portfolio under `projects/squidsat-mission/sound`. Do not
re-make it. The approved mix is `squidsat_mix.wav` (175.0 s). The film with sound is made in two steps:

1. `endcard.py PICTURE.mp4 sdsl_logo.webp held.mp4` adds a 2.2 s hold on the lab's logo and the end card.
   It is written for 1280x720 at 30 fps (`W, H, M = 1280, 720, 52`, the logo and font sizes, `fps=30`, `-r 30`).
   For a larger picture these must be scaled; the times in it (0.8, 1.8, 3.4, 173.0) must stay as they are.
2. Put the mix on it without re-encoding the picture, as `build.py` does:
   `ffmpeg -i held.mp4 -i squidsat_mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -movflags +faststart out.mp4`

The result must be 175.0 s.

## Still open with the team

- How far the Luminosity metasurface extends. No figure was found; the film shows 67 mm, from the CAD.
- The DANT card still lists "Zephyr RTOS" in its small stats line. The team only asked for it to go from the EPS card.
