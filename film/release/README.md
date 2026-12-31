# Release shot, footage half

`release.py` builds the release shot (film time 1:12.8 to 1:26.8 in the locked cut; 0:46.6 to 1:00.7 in the cut it was written for) from the original deployment GIF, at its own framing: 4.7 s of waiting, the
release, then the real pan. SquidSat (a rendered CAD pass) replaces the two cubes. The station's window frame carries on across
the lens and hides the change to 3D, which comes from `../scene/ending.py`.

Working files not in the repo: the GIF's frames (`w/`), the rendered SquidSat pass (`satp/`) and its offsets (`info.json`).
Because of that, `../render/release_from_film.py` lifts the finished shot from the first release when the film is rendered again.
