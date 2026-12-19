"""Flag potentially detached facade fixtures. Box proximity is a screening test."""
from collections import Counter
import numpy as np

FIXTURES=set("ac awning blind bracket canopy compressor condenser doorbell grille hanger intercom planter rail shade shutter tray light pull handle picket slab".split())


RESIDENT_DETAILS = {
    "screen","screen joint","slat","roller","anchor","button","clamp","hook",
    "letterbox","mount","privacy band","solid guard","valance","window box",
    "awning roller","canopy edge","conduit","cross rail","entry post","entry shade",
    "privacy","return rail","shutter box","side guard","visor","kick plate","canopy lip",
}


def isolated(rows, tolerance=.015, *, details=False):
    fixtures=FIXTURES | RESIDENT_DETAILS if details else FIXTURES
    # Search connected components from fixtures to wall-scale geometry.
    # Rotated details get a conservative enclosing cube. Roof triangles
    # are excluded, so review any flagged eave attachments visually.
    boxes=[r for r in rows if r[7]!='roofMesh']
    centers=np.array([r[:3] for r in boxes])
    half=np.array([r[3:6] for r in boxes])*.5
    for i,r in enumerate(boxes):
        if any(r[8:11]):
            half[i]=np.linalg.norm(half[i])
    low,high=(centers-half).T.copy(),(centers+half).T.copy()
    linked=set(i for i,h in enumerate(half) if np.prod(h)>1 and boxes[i][7] not in fixtures)
    orphan=set()
    for i,r in enumerate(boxes):
        if r[7] not in fixtures or i in linked or i in orphan:continue
        queue={i}
        seen=set()
        while queue:
            j=queue.pop()
            if j in linked:
                linked.update(seen)
                break
            seen.add(j)
            close=(low[1]<=high[1,j]+tolerance)&(high[1]>=low[1,j]-tolerance)
            for k in (0,2):
                close &= (low[k]<=high[k,j]+tolerance)&(high[k]>=low[k,j]-tolerance)
            touching=set(np.flatnonzero(close))
            if touching & linked:
                linked.update(seen)
                break
            queue.update(touching-seen)
        else:
            orphan.update(seen)
    return [boxes[i] for i in sorted(orphan) if boxes[i][7] in fixtures]


if __name__=="__main__":
    from tools.jane_refinement import sites, family
    from tools.review_paired_towers import build
    for fid,num,plan,indices,root,current in sites():
        model=build if fid==10 else family(fid).build
        faults=isolated(model(num,stage=current))
        print(num,Counter(r[7] for r in faults),[row[:3] for row in faults[:2]],flush=True)
