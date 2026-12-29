# The cartoon 3D look (`toon3d`)

For **one moment told in under a minute, from the grass**: vertical Shorts and Reels with cameras next to the players, a view through a player's own eyes, and a change from a real clip into 3D.
For whole matches, stats, tactics boards and ten-minute videos use `stadium`; it is faster and shows shape better.
When the picture should look like the real match, plan the shots here and render them in `real3d`: see [real-3d.md](real-3d.md).

Contents: [What it draws](#what-it-draws) · [Set up](#set-up) · [One picture](#one-picture) · [Kits](#kits) · [A stadium that lives](#a-stadium-that-lives) · [The goal and after it](#the-goal-and-after-it) · [From a clip into 3D](#from-a-clip-into-3d) · [Point of view](#point-of-view) · [The strike](#the-strike) · [Check a film before you show it](#check-a-film-before-you-show-it) · [Rules for the edit](#rules-for-the-edit) · [Limits](#limits)

## What it draws

Players with a skeleton and real proportions, two-tone shading with crisp shadows, cloth folds, a full bowl stadium with fans who sing, wave flags or fall silent, people round the pitch, grass blades close to the lens, worn grass in front of the goals, nets, ground rings and lines.
`example-three-chances/` is a complete 50-second Short in 38 pictures, last goal of Real Madrid 2-3 Barcelona (23 April 2017). Read its `film.py` (who runs where) and `shots.py` (one function per shot) before you write your own.

## Set up

```bash
pip install -r SKILL/scripts/requirements-toon3d.txt        # moderngl and OpenCV; no graphics card and no browser needed
python SKILL/toon3d/example-three-chances/shots.py sheet out.jpg 0.9 14.6 17.6 36.1
cd SKILL/toon3d/example-three-chances; for k in 0 1 2 3; do python shots.py part $k 4 frames & done; wait     # the whole film as numbered pictures
ffmpeg -framerate 30 -i frames/%05d.jpg -i sound.wav -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -shortest film.mp4
```

On 4 cores without a graphics card count on 8 to 15 seconds of work for one second of video, so 50 seconds take about 10 minutes. Linux or Windows; macOS has too old an OpenGL.

## One picture

```python
S = Stage(1080, 1920)
messi = S.player('barcelona-2017', 'MESSI', 10, skin='#e8b592', hair='#5a3520', beard='#8f5630', height=1.70, under='#2f74cf')
cam = Cam(eye=(40, 1.2, 0), at=(37, 1, -3), fov=44)
img, mask, depth = S.shoot(cam, [(messi, 37, -3, yaw, run(phase))], ball=(38, .11, -3), dim=.7, spot=(37, -3, 3), marks=[ring(37, -3, 1.2, '#ffd21f')])
```

The pitch is in metres with **0,0 at the centre spot**: x -52.5 to 52.5, z -34 to 34, y up. That differs from the stadium look, which counts from a corner.
Poses are plain numbers in degrees (`P(lean=8, Lkn=92, ...)`); `mix` blends two and `run(phase)` is the run. Take the phase from the ground covered (`travelled(path, t) / 2.7`), or the feet slide.

**Better than hand-made poses:** recorded movement. `real3d/moves.py` holds short pieces of real runs, turns and shots; `solve` and `shoot` take them as `dict(turns=R)`, one turn for each bone. `film.py` in the example shows both, and uses the recordings for every run and for the strike.
A run seen from the front, a shot and a man slowing down are the three poses that look wrong first when made by hand.

- `turf=(x, z, radius, half width)` in `shoot` grows grass blades round a place far from the lens, for a low camera that looks across the pitch.
- `under='#2f74cf'` gives a man a tight long-sleeved shirt below his jersey, as Messi wore; `long=True` is for a kit with long sleeves.

## Kits

`kits.py` holds one small dict per kit: shirt, stripes, collar, cuffs with hoops, side stripes, number colour, shorts, socks with bands. Look up what both teams wore **in that match**, copy the nearest dict, and check it next to a photo.
Plain shirts read as toys; the stripes, the cuff and the side line do most of the work. Name and number go on the back. No crest and no sponsor.

## A stadium that lives

An empty edge round the pitch and a crowd that never changes are what make a film look like a demo. All of this is in `shoot`:

```python
S.shoot(cam, people, cheer=.42, flags=1.0, jump=.35)      # the home side attacks: arms and scarves up, flags waving
S.shoot(cam, people, stun=.62, flags=0, jump=0)           # the visitors have scored: hands on heads, nobody jumps
S.worn = 0                                                # a new pitch; 1 is the worn grass of a late winter match
```

- **Whose stadium is it?** Only the fans of the team that is happy cheer. After an away goal the bowl goes quiet, and that says more than a caption.
- **People round the pitch:** `crew(cam, t)` in the example's `film.py` gives the photographers with their lenses, stewards, the coach and the bench that this camera can see, and leaves out the rest, so it costs little. Kits `press`, `steward`, `coach`, `bench`; `pants=` on `player` makes long trousers. Give the coach a face of your own invention, never the real man's.
- **The referee** is a player like the others: he runs behind the ball, about 12 metres off.
- Flags carry the club's colours and nothing else: `Stage(flags=(white, main colour, trim))`.

## The goal and after it

**The banner** says who, when, the pass and the score: `banner('GOAL', 'MESSI', 'ASSIST  JORDI ALBA', '90+2', 'RMA 2-3 FCB', head, colour1, colour2)`, then `slide(im, card, t, (from, to, height))`. `face(name)` draws the head from the film's own player. Keep it in the top fifth and up for two seconds.

**The celebration** has to be what he really did. Look it up; it is often the picture people remember. Messi held his shirt up to the Madrid fans and got a yellow card for it.

```python
shirt = S.sheet(kits.loose('barcelona-2017', 'MESSI', 10))                # a shirt nobody is wearing
S.shoot(cam, people, props=[('sheet', shirt, points)])                    # points: 25 x 25 places in the world, top row first
S.shoot(cam, people, props=[('box', matrix, '#ffd21f')])                  # a card, a camera, a microphone
```

`shows()` in the example's `shots.py` puts both hands on the shoulders of the shirt with `rig.reach` and lets the cloth swing.
Teammates who run in are our own guess of where they were. Say in the description that positions are rebuilt.

## From a clip into 3D

The viewer sees the real moment, it freezes, and the same moment is 3D before a second and a half has passed.

```python
still = read_clip('clip.mp4', 0.5, W, H)                               # the frozen picture
cam, miss = match_camera([(x, y), ...], [(0, 0, 9.15), ...], W, H)     # five or more points you can name on the pitch
img, mask, _ = S.shoot(cam, players)                                   # players in the poses of that picture
frame = change(still, img, mask, u)                                    # u = 0 all clip ... 1 all 3D
```

1. The clip runs 1 to 2 s, then stands still for a sixth of a second. The person the video is about is in the very first picture, with name or number readable, and in the middle when it stops.
2. `change` over about 0.6 s: the players turn first, then a ring of grass-coloured strokes opens to the edges.
3. 3D stands still for a moment in the same pose, then the camera moves. That is when the viewer sees it is a real place.

`match_camera` returns how far off it is, in pixels. Above about 6, one of the points is wrong. With few lines in the picture, place the camera by eye instead: the change hides small differences, but not a player of the wrong size.
Going back, cut from 3D to the clip on the same thing in the same place, such as the ball in the net. No effect needed.
`example-three-chances/opening.py` does all of it: `clip.json` holds the link, the licence, the moment and where the upright picture looks (`x`, which follows the man); the video goes next to it as `clip.mp4`. It draws the same men in the kit of **that** match, changes, pulls back and whips over to the first shot of the story.

### Which clip

**Only a clip the user has the right to publish.** Say so once, then offer these, best first:

1. The user's own recording, or a clip they bought.
2. A video marked **Creative Commons Attribution**: on YouTube use the filter "Creative Commons", or open the description to the end. Real Madrid's own channel marks some older La Liga videos this way. Use the official channel only; fan channels often put that mark on footage that isn't theirs. Keep the link, name the channel and the licence on the picture and in the description, and say that it was edited.
3. No clip: open on the 3D picture. `tv()` makes one of our own pictures look like television, for tests only.

A mark on YouTube says what the channel allows. League or broadcaster may still hold rights and YouTube can still block or claim the video, also when the clip is short. Tell the user that before they post.
YouTube refuses downloads to cloud servers: the user downloads the file on their own computer and adds the folder, or drops the file into the chat.
If the clip is from another match than the story, never let voice or text say that it is this one.

## Point of view

Put the camera at the player's head (about 1.70 m), pass him as `hide_head`, keep his arms in the picture and tell the viewer who he is: "You're Marcelo". Give the viewer a choice ("pull the shirt") before you show what he did.

## The strike

Three flat pictures of about 0.07 s each, the player's outline in club colours with lines from the ball, then the camera flies behind the ball. Once per video, on the goal. Keep it to those three pictures: more flashing is unpleasant and can harm people with epilepsy.

## Check a film before you show it

1. Look at every picture change: is the man the voice names in the frame in the first quarter of a second?
2. Look at five frames in a row wherever a hand reaches or a ball is touched. A solved arm can jump from one answer to another; blend between two fixed poses instead.
3. On the strike the ball has to touch the boot in the frame where the kick sounds.
4. Put the same moments of the video you learned from next to yours. Size of the men, height of the camera and brightness of the grass differ most.

## Rules for the edit

- A new camera about every 1.5 seconds in a Short, never the same picture for more than 3, and always for a reason in the sentence.
- One thing bright. `dim` and `spot` darken everyone the voice isn't talking about.
- Something on the screen counts or changes: chances left, metres, minutes.
- Text in the middle of the picture, never in the bottom fifth. Few words in capitals.
- End on a question the viewer can answer with one number.

## Limits

- Player positions and poses are rebuilt from match reports. Say so in the description.
- No faces of real people: hair, beard, skin and height only.
- `fav.py` does not know this look yet: script, facts, storyboard page and posting text work as usual, the shots are Python functions as in the example.
