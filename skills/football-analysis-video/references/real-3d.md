# The realistic 3D look (`real3d`)

For **one moment in a Short that should look like the real match**: people with natural bodies, skin and hair, shirts that hang and swing, movement recorded from real people, a night match under floodlights with a full stand.
It is drawn in Blender, from Python, with no window and no graphics card. The picture is much better than `toon3d` and costs much more time: 15 to 30 seconds a picture on 4 cores, so 24 pictures a second makes **about 9 minutes of work for one second of video**.

Contents: [Which 3D look](#which-3d-look) · [Set up](#set-up) · [One picture](#one-picture) · [Movement](#movement) · [Shirts](#shirts) · [Light and stand](#light-and-stand) · [A whole shot](#a-whole-shot) · [Being right](#being-right) · [Limits](#limits)

## Which 3D look

| | `real3d` | `toon3d` |
|---|---|---|
| Looks like | A football game on a console, at night | A drawn sports cartoon |
| One second of video | about 9 minutes | about 45 seconds |
| Players move | from recordings of people running and shooting | from numbers |
| Use it for | the final version of a short 3D scene | storyboards, tests, quick Shorts |

Plan every shot in `toon3d` first: the paths, the ball, the cameras and the words are the same numbers in both. Go to `real3d` when the user has said yes to the shots.

## Set up

```bash
pip install -r SKILL/scripts/requirements-real3d.txt        # Blender as a Python package (bpy), SciPy, OpenCV
cd SKILL/real3d/example-three-chances
python film.py 10 0,22,44                                   # three pictures of the shot on goal, in raw/
```

`bpy` needs the Python version it was built for (Python 3.13 for Blender 5.3). Everything else is in the folder: `people.npz` (the body) and `moves.npz` (the movement).

## One picture

```python
from world import *; import moves as M
G = Ground()                                                  # pitch, stand with 49,000 people, boards, goals, ball, floodlights
p = Footballer('barcelona-2017', 'MESSI', 10, height=1.70, skin='#e2ab89', hair='#33201a', beard='#7a4a2c')
R, air = M.cycle('run', .3)                                   # a moment of a recorded run
m = p.frames(M.named(M.turned(R, yaw)), M.CANON)
p.place(m, (37, -p.low(m) + air, -3), first=True)             # his hips here, his boots on the grass
G.ball_at((38, .11, -3)); G.grass_at(37, -3, 9)               # real blades 9 metres round this place
camera((40, .5, -6), (37, .95, -3), 38, focus=(37, 1, -3), stop=2.2); quality(720, 1280, 8)
```

The pitch is the one of `toon3d`: metres, 0,0 at the centre spot, y up. Kits come from `toon3d/kits.py`.

## Movement

- `cycle('jog' | 'run', phase)` is one recorded stride. Take the phase from the ground covered (`phase()` in the example), or the feet slide.
- `clip('shot', t)` is a recorded shot with the left foot, `t` = seconds from the touch. The hips come with it, counted from the ball, so foot and ball meet. For a right-footed player mirror it with `mirrored`.
- `pose(P(...))` takes the numbers of `toon3d`, for what nobody recorded: a lunge, a dive. Always mix it in and out over 0.2 to 0.3 seconds with `blend`.
- `look()` in the example turns the head to the ball. Players who don't look at the ball are the first thing that seems wrong.

## Shirts

Shirt and shorts are simulated: give `place` the real time step `dt`, also in slow motion, and call it a few times before the first picture of a shot (`Film.scene(cut=True)` does nine steps). `under='#2263bd'` puts a tight long-sleeved shirt below the jersey, `full=1.8` makes a beard thick. Both help viewers tell two men in the same kit apart. Only men near the camera need the simulation (`near=True`); the others keep the simple version and cost almost nothing.

## Light and stand

The floodlights stand on both sides, one side stronger, so that faces and shirts have a light and a dark side. Everything beyond the pitch works out its own light in its material: one ray and no flicker. Keep the stand darker than the grass, or the picture turns grey.
Floodlights from 60 metres up leave eyes and beards black in a close picture. `G.fill_light()` once, then `G.fill_at(eye, at, 130)` before a render, puts a soft lamp beside the camera; 0 turns it off. More than about 200 makes faces flat.
Check kit colours in the finished frame, after light and grading, next to a photo of that match. `quality()` uses the colour transform "Khronos PBR Neutral" because Blender's usual one (AgX) turns club blue and red pale.

## A whole shot

`film.py` renders raw pictures and skips the ones that exist, so a stopped run goes on where it was. `finish.py` puts words, score, the change from clip to 3D and the sound on top; that takes seconds, so words can change without rendering again.
Render at 720x1280 and let `finish.py` bring it to 1080x1920. Look at three pictures of every shot before you start all of it.

## Framing

- Men fill about half the height of the picture when the clip turns into 3D. From a camera in the stand that means a long lens (6 to 7 degrees at 30 metres), low, and a little ahead of them, so that chests and faces show.
- The ball is in the picture at every kick. Slow the last tenth of a second before the touch to about 0.8 seconds, and let the ball come in from the side it was passed from.
- A new picture every 1 to 3 seconds. Split a shot at a word (`CUTS`) before you lengthen it.

## Being right

Look up who passed to whom, which foot, which corner, where the keeper went, and the kits **of that match**. Reports rarely give exact spots: those are ours, so say so in the description. Two reports are better than one: ours first had Marcelo lunge for the ball, but the reports say only that Modrić stuck a leg out and that Marcelo let the man go.
A player who only stands in the way of the camera is a mistake; give him what he did, or move the camera.

## Limits

- **No faces of real people on moving players.** Hair, beard, skin and height only; every face is made up, and every man gets a different one.
- Hands don't hold things on their own, and players don't touch each other's shirts by themselves.
- No motion blur; slow motion hides that, a fast pan doesn't.
- No crest, no sponsor.

## Thanks

The body is made from the [MakeHuman](https://github.com/makehumancommunity/makehuman) base mesh and targets (CC0). The movement: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
