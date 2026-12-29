"""Where the code lives. Importing this puts every folder on the path, so modules and match folders write `from kit import *` wherever a file is.

    find/     before the script: matches, transcripts, topics that work, a reference video, where viewers left
    story/    the script: opening lines, the read-through, the storyboard page
    draw/     every picture: engine, players, camera, graphics, shot maps, heat maps, the 9:16 frame
    sound/    voice and mix
    review/   what is checked before and after a render
    publish/  thumbnails, titles, descriptions
"""
import os, sys

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(SCRIPTS, '..', 'assets')
ALL = [SCRIPTS] + [os.path.join(SCRIPTS, d) for d in ('find', 'story', 'draw', 'sound', 'review', 'publish')]
sys.path[:0] = [p for p in ALL if p not in sys.path]
