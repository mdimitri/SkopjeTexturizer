"""Published overrides separate from the historical review baselines."""
from tools.family_cycle import review_stage
from photogrammetry.surveys.star_aerodrom.complex_detail import FAMILIES, IDS, SKOP

RANKS=[
    (155,354570873),(17,89),(152,476196405),(155,1174843243),
    (20,35),(155,284468249),(146,284663587),(21,81),
    (21,79),(153,136174336),(154,38001275),(148,958603638),
    (23,41),(147,37977905),(16,116),(23,37),
]

def approved_stage(f,num):
    if num in IDS and FAMILIES[IDS.index(num)]==f:
        return 9 if num in SKOP else 8
    if (f,num) in RANKS:
        return 7
    return 6 if 20<=f<=22 else review_stage(f,num)
