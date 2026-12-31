# SquidSat Showcase

Flight hardware design files and film for SquidSat, the 3U CubeSat built by the
Sun Devil Satellite Laboratory (SDSL) at Arizona State University.

## Electrical

| Board | Folder | Altium source | STEP | Gerbers |
|---|---|---|---|---|
| Onboard computer Rev1 | `electrical/OBC/Rev1` | yes | generated | not exported yet |
| Onboard computer Rev2 | `electrical/OBC/Rev2` | yes | generated | not exported yet |
| Power system V0.5 (routed) | `electrical/EPS/V0.5` | PCB only | generated | not exported yet |
| Power system V1 (not routed yet) | `electrical/EPS/V1` | yes | no | no |
| Battery Rev1 | `electrical/battery/Rev1` | yes | generated | not exported yet |
| Connector V1.5 | `electrical/connector/V1.5` | yes | generated | not exported yet |
| Backplane V0 | `electrical/backplane/V0` | yes | generated | not exported yet |
| Solar deployment V1 | `electrical/solar-deployment/V1` | yes | generated | not exported yet |
| Deployable antenna (DANT) Rev1 | `electrical/DANT/Rev1` | yes | official | official |
| Foot switch | `electrical/foot-switch` | yes | official | not exported yet |

"Official" files were exported from Altium by the board's designers. "Generated"
STEP files were built from the PcbDoc by `film/tools/step_export.py`. They
hold the board outline, holes of 0.6 mm and up, and every component body. They
are for fit checks and rendering, not fabrication. The placement method was
checked against the official DANT STEP: 140 of 141 bodies match within 0.15 mm.

DANT also uses the PhilsLab Altium libraries, which are third party and not
included here.

## Mechanical

- `mechanical/bus`: full SolidWorks assembly. Open the top-level `.SLDASM`.
- `mechanical/frame-v6`: frame assembly V6.

## Docs

- `docs/SSC26-P1-30_SquidSat_paper.pdf`: SmallSat paper
- `docs/SQ-019_PDR_SRR.pdf`: preliminary design and requirements review

## Shorts

[13 vertical shorts](media/shorts/README.md) made from the same models. They were made before the team's
review of 30 December 2026, so they show the earlier payload names and battery.

## Film

**[Watch SquidSat Mission on YouTube](https://youtu.be/N4NNtDfrl2c)** (version 2, with the team's review changes).

A 2:53 film: each board assembles and powers up, the stack closes into the
satellite, SquidSat leaves the station, deploys its antennas and panels, makes first
contact, and the four payload experiments are shown before a last orbit.
`film/render` has the full render and edit scripts ([how to render it at a higher resolution](film/render/HIGH_RES_HANDOFF.md)); The finished
sound and score are built by the scripts in the [portfolio repo](https://github.com/bjornhbengtsson/blender-portfolio/tree/main/projects/squidsat-mission/sound);
`film/audio` holds the first sound pass, made for an earlier, shorter cut.
Storyboard frames are in `film/storyboard`.

In `film/scene`, `film.py` covers the assembly and `ending.py` the deployment and
downlink. Each is one function of time, so any moment can be a
still. It needs Blender 5.3 or newer.

```
cd film/scene
blender -b -P film.py -- --stills 6.8,16.9 --look milky --pct 100 --samples 64
blender -b -P film.py -- --range 0 45 --fps 12 --look milky --engine eevee --pct 50
```

The first line renders stills in Cycles. The second is a fast EEVEE motion
preview. Looks are `milky`, `violet` and `amber`. An RTX card is used if found.
Titles are drawn afterwards by `titles.py`.

`film/tools` rebuilds the board data from Altium: `board_prep.py` (PcbDoc to
textures and parts) and `step_export.py` (PcbDoc to STEP).

The light on the traces shows where nets run. It is not a circuit simulation.
Wire paths are inferred, because the CAD has no harness. The miniature patch
antenna (MPA) is drawn from its designer's layout of the patch.
