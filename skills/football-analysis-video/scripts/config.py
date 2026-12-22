"""Loads the match folder (match.json, audio/, img/) that every other module works from.

The folder is taken from the FAV_MATCH environment variable; fav.py sets it from --match.
"""
import json, os, re, sys

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(SCRIPTS, '..', 'assets', 'fonts', '')
MATCH_DIR = os.path.abspath(os.environ.get('FAV_MATCH', '.'))
AUDIO = os.path.join(MATCH_DIR, 'audio', '')
PHOTOS = os.path.join(MATCH_DIR, 'img', '')
VERT = os.environ.get('VERT') == '1'   # built from short.py: 1080x1920, or 1080x1350 with FEED
FEED = VERT and os.environ.get('FEED') == '1'

try:
    with open(os.path.join(MATCH_DIR, 'match.json'), encoding='utf-8') as fh:
        CFG = json.load(fh)
except FileNotFoundError:
    sys.exit(f'No match.json in {MATCH_DIR}. Create a match folder with: fav.py new <folder>')

TOPIC = 'score' not in CFG            # an explainer about a tactic, team or player: no result, scorebug or goal tracker
CFG.setdefault('goals', [])

HOME, AWAY = CFG['home'], CFG['away']

# One font for all text, for languages the default fonts can't write. A file in the match folder wins over a bundled one.
FONT = CFG.get('font') or {'bn': 'HindSiliguri-Bold.ttf', 'as': 'HindSiliguri-Bold.ttf'}.get(CFG.get('language'))
if FONT:
    FONT = next((p for p in (os.path.join(MATCH_DIR, FONT), FONT_DIR + FONT) if os.path.isfile(p)), None) or sys.exit(f'font {FONT} not found in {MATCH_DIR}')
LABELS = CFG.get('labels', {})         # on-screen words the renderer writes itself, translated
DIGITS = str.maketrans('0123456789', {'bn': '০১২৩৪৫৬৭৮৯', 'as': '০১২৩৪৫৬৭৮৯', 'hi': '०१२३४५६७८९', 'mr': '०१२३४५६७८९', 'ne': '०१२३४५६७८९'}.get(
    CFG.get('language'), '0123456789') if CFG.get('digits') == 'native' else '0123456789')


def say(s):
    """Swaps the renderer's own words (GOAL!, MATCH STATS...) for the match's language, and its digits when "digits" is "native"."""
    for k in sorted(LABELS, key=len, reverse=True):
        s = re.sub(rf'(?<!\w){re.escape(k)}(?!\w)', lambda m: LABELS[k], s)
    return s.translate(DIGITS)
