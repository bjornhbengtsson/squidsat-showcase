# Picture lock

Locked 27 December 2026: 5,184 frames at 30 fps (2:52.8). Sound is being made against this timing.
Re-rendering at a higher resolution is fine. Do not change any shot length or event time in `film/scene`, `film/release` or `film/render/cut.py`.

## Team review, 30 December 2026

Wording and model changes asked for by the SquidSat team (see `scene/titles.py`, `scene/patch.py`, `scene/film.py`). No time changed:
the six-cell battery's second row rides with the first, and the patch antennas travel with the panels they sit on, so nothing new
lands and nothing lands at a different moment. The film is still 172.8 s; `render/settings.py` chooses its size and 30 or 60 fps.
This is version 2 of the film: https://youtu.be/N4NNtDfrl2c. Checked against the first release after rendering: 5,184 frames, and the
black runs and cuts fall on the same frames.
The release shot (1:12.8 to 1:26.8) is lifted unchanged from the first release (`render/release_from_film.py`).

## Second team review, 1 January 2027

Three more changes (see `scene/film.py`, `scene/titles.py`): the six 18650 cells now sit in the two battery holders, the PEEC card
says "GaN devices" instead of "GaN switches", and the MPA card credits "Payload by SDSL". No time changed: the cells are fixed to
their holders and arrive with them, so there is no new movement. This is version 3 of the film. Checked against version 2 after
rendering: 5,184 frames, and the black runs and cuts fall on the same frames. The YouTube link above is still version 2.
