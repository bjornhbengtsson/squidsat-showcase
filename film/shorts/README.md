# Vertical shorts (1080 x 1920, 30 fps)

1. Render: `python3 boards.py BATT|EPS05|OBC2|CONN|DANT|ALL out_dir 60 7`, or `python3 film_cuts.py build|hello out_dir 60 10`
2. Music: `python3 music.py out_dir NAME.wav`. Original; the notes follow the parts as they land. The two film shorts use `python3 film_music.py build|hello NAME.wav`.
3. Finish: `python3 edit.py NAME out_dir short.mp4 [NAME.wav]`. Wait for `hero.json`, which places the title's pointer.
