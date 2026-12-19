from group import *
# Traced local roof rectangles in metres. Z increases towards the lower tile edge.
plans={
63:[(-30,-16,2,-10),(-16,1,10,-4),(1,15,9,-4),(15,19,10,-13),(19,33,2,-10)],
67:[(-31,-17,4,-10),(-17,-2,11,-4),(-2,14,10,-4),(14,18,9,-13),(18,32,1,-11)],
73:[(-28,-20,9,-4),(-20,-8,11,-6),(-8,-2,9,-4),(-2,6,6,-9),(6,13,8,-9),(13,25,6,-8)],
79:[(-27,-19,6,-6),(-19,-8,6,-9),(-8,0,6,-6),(0,7,10,-1),(7,15,12,-2),(15,27,11,-2)],
81:[(-31,-18,6,-4),(-18,-13,10,-11),(-13,0,2,-11),(0,12,2,-11),(12,17,11,-11),(17,31,9,-4)],
85:[(-32,-18,10,-4),(-18,-13,10,-12),(-13,4,2,-10),(4,12,2,-11),(12,17,10,-11),(17,30,10,-4)],
71:[(-14,0,6,-14),(0,14,6,-14)]}
if __name__=='__main__':
 for n,plan in plans.items():
    levels=int(tags[ids[n][4:]]['tags']['building:levels'])
    pitch=read(d/'fit75.json')['pitch']
    runs=[[l,r,f,b,levels,levels*pitch+.2] for l,r,f,b in plan]
    data=dict(family='court',pitch=pitch,runs=runs,views={},tiles=[[round(x*8+544) for x in [a[0] for a in plan]+[plan[-1][1]]],[208+a[2]*8 for a in plan],[208+a[3]*8 for a in plan],levels,'court'],reference=[75,77] if n in [73,79] else [65,61,83,87],confidence='Inferred elevations. OSM levels and satellite plan.')
    (d/f'fit{n}.json').write_text(json.dumps(data,indent=2))
