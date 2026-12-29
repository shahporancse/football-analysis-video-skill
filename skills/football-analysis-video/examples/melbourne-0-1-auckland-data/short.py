import breakdown as B
from kit import *
from vertical import full

SEGS = [full(B.network, None, ('MELBOURNE VICTORY', 'WHO PASSED TO WHOM', HOME_COL)),
        full(B.heat, None, ('LOGAN ROGERSON', 'WHERE HE HAD THE BALL', AWAY_COL)),
        full(B.goal, 0, ("GOAL  ·  64'", 'REAL POSITIONS', AWAY_COL))]
