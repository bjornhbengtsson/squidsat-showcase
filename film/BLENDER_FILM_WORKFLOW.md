# Blender film workflow

How to make an engineering film from real CAD, one approval at a time.

**The rule:** never render more than the next decision needs. Fixing a storyboard frame takes seconds. Fixing a finished render takes hours.

| Stage | You get | Quality | You decide |
|---|---|---|---|
| 1. Brief | Half a page | Text | Is this the right film? |
| 2. Source data | Clean CAD and board files | Checked | Is it accurate and current? |
| 3. Storyboard | 15 to 25 numbered frames | 960x540, about 25 samples | Order, framing, timing |
| 4. Look test | 5 frames in 2 or 3 styles | Same | Colours, background, titles |
| 5. Stills | One polished frame per shot | 1920x1080, 64+ samples | Lighting, materials, text |
| 6. Motion test | Whole film, rough | EEVEE, 640x360, 12 fps | Speed and camera moves |
| 7. Final render | Whole film | Cycles, 1080p, 30 fps | Final check |
| 8. Audio | Finished film | n/a | Sound and music |

Don't start a stage until the one before it is approved. If a later stage breaks something, go back to the cheapest stage that can fix it.

## 1. Brief

Write down:

- **Story:** one sentence.
- **Length:** in seconds.
- **Reference:** a video or image, and what you like about it (camera, light, titles or pace).
- **Must show:** the parts or facts that have to appear.
- **Ending:** the last image and the feeling it leaves.

## 2. Source data

- Use real CAD and layouts. For Altium boards, the PcbDoc already holds the copper, parts and 3D bodies, so Gerbers aren't needed for animation.
- Check the revision, and that the board is actually routed.
- Test any converted file against one official export before trusting the rest.
- List what's missing (no harness, no layout) and decide: leave it out, show a blank, or infer it and say so.
- Take every number on screen from a paper, datasheet or schematic.

## 3. Storyboard

- Build the film as one function, `pose(t)`, that places every part, light and the camera for any second `t`. Any moment can then be a still, and the stills always match the final motion.
- Keep all timing in one table at the top of the script.
- Pick one or two frames per beat: one mid-action, one at rest.
- Number the frames and list the time, action and camera move under each.
- Look for bad framing, hidden subjects, dark shots and beats that are hard to follow.

## 4. Look test

- Choose about 5 frames that cover a close-up, a title, a wide shot and the hero shot.
- Change only the look. Keep the camera and timing the same so the comparison is fair.
- Put versions side by side.
- Use photos as colour references. Make your own version of the image unless you have the rights to it.

## 5. Stills

- Polish one shot at a time.
- Draw titles in 2D over the render, not inside Blender. Text changes then take seconds.
- Check title facts, and that the leader line points at the right part.

## 6. Motion test

- Use EEVEE. It is fast on an RTX card and good enough to judge motion.
- Watch once for story, once for speed, once for mistakes.
- Give titles about 2 to 3 seconds to read. Technical ones need longer.

## 7. Final render

- Use Cycles with OptiX. EEVEE and Cycles light scenes differently, so render 3 Cycles stills before the full run.
- Render numbered image files, never straight to video. A crash then costs one frame.
- Make the script skip finished frames, so it can stop and resume.
- Rerender only the shots that changed.

## 8. Audio

- Start only when the picture is locked.
- Export the time of every event (part lands, title types, cut to black) from the timing table, so sounds hit on the exact frame.
- Order: silence, then effects, then music.

## Giving feedback

Use the frame number, what is wrong, and what you want:

- "Frame 9: too high. Lower the camera and get closer."
- "Frame 3: more technical text, taken from the paper."
- "Between 12 and 13: too fast. Add a second."

Say what works too, so it doesn't get changed by accident.

## Files

```
film/
  scene/        film.py, ending.py, science.py, titles.py, board data, satellite.blend, sky.png
  render/       the full render and the cut; HIGH_RES_HANDOFF.md
  storyboard/   numbered frames
  tools/        CAD and Altium converters
```

Commit after each approval, with a message like `storyboard approved`. You can then always return to a version you liked.

## Prompt to start the next film

```
Make a [length] second Blender film about [subject].
Story: [one sentence]
Reference: [link or file]. I like its [camera / light / titles / pace].
Source files: [folders or links]. Text facts come from: [paper or datasheet].
Follow BLENDER_FILM_WORKFLOW.md. Start with the brief and a numbered
storyboard from the real CAD. Stop for my approval at each stage.
Tell me what is missing or guessed.
```

## Lessons from SquidSat

- The chip first highlighted on the battery board was a level shifter, not the protection IC. Check every callout against the parts list.
- Underside parts were flipped the wrong way. Comparing with one official STEP file showed the fix.
- Payload boards hid the wiring shot. Changing the order fixed it, not the camera.
- Documents disagreed on where boards sit. Ask the team before polishing those shots.
- The team's review came after the final render and cost a second full render: payload names, credits, the cell count and
  the patch antenna's place were all wrong. Send the team every title card and one still of each model at the stills stage.

## Improve this next time

Add a line after each film: what took longest, what was redone, and which stage should have caught it.
