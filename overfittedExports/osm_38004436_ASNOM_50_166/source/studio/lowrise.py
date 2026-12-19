from group import *
# Each roof run follows one visible plane group. Coordinates in local metres.
plans={
46:([-29,-17,-8,11,29],[5.3,5.3,5.5,7.8],[-6,-6,-6,-2],['cdc4b9','c3b9a7','cfc6b8','716d6c'],[44,48]),
50:([-28,-18,-8,1,11,28],[6,5.8,6,5.5,2],[-5.3,-5.3,-5.3,-6,-8],['777986','82828a','656978','7c7c88','747477'],[48,44]),
52:([-31,-22,-11,0,17,31],[4.4,4.1,7,6.4,5.9],[-8,-6,-4.9,-4.9,-5],['c4bcb0','716a65','948e85','898783','828080'],[54,56]),
62:([-32,-23,-10,0,11,32],[6.4,6.6,6.7,6.5,3],[-4,-4,-4,-5,-8],['878383','8b8381','857b75','966660','904846'],[56,58,60]),
66:([-28,-19,-10,0,11,20,28],[4,4,4,4,7,7],[-7,-7,-7,-7,-4,-4],['d9cdb4','a39893','d9ceb7','d6cab7','cec3ac','d5cab5'],[64]),
70:([-26,-17,-9,-1,7,17,26],[7,7,4.5,4,4,4],[-3,-3,-6,-6,-6,-6],['ac9789','a89a87','ab9784','9b5b54','938377','bfac94'],[68,74])}
for n,(xs,fs,bs,tones,neighbors) in plans.items():
 levels=int(tags[ids[n][4:]]['tags']['building:levels'])
 pitch=float(np.median([read(d/f'fit{m}.json')['pitch'] for m in neighbors]))
 pitch=np.clip(pitch,2.88,3.16)
 runs=[[l,r,f,b,levels,3.12+pitch*(levels-1)] for l,r,f,b in zip(xs,xs[1:],fs,bs)]
 cfg=dict(family='court',pitch=pitch,runs=runs,views={},tiles=[xs,fs,bs,tones,neighbors],reference=neighbors,tones=tones,confidence='OSM storeys and manually traced roof offsets. Contextual front and rear.')
 (d/f'fit{n}.json').write_text(json.dumps(cfg,indent=2))
