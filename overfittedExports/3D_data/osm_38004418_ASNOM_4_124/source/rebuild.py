"""Final modelling pass. Input is the frozen pre-detail geometry in local metres."""
from pathlib import Path
import math,json,gzip,sys
def details(rows):
    out=[];seen=set()
    # Find outward normals from paired sill and glass positions, including rotated wings.
    openings={}
    for b in rows:
        if b[7] in ('pane','window'):
            x,y,z,w,h,t=b[:6]
            openings.setdefault(round((y-h/2)*2),[]).append(b)
    def add(b,tag,x,y,z,w,h,t,col):
        a=b[10] if len(b)>10 else 0
        C,S=math.cos(a),math.sin(a)
        out.append([round(b[0]+x*C+z*S,5),round(b[1]+y,5),round(b[2]+z*C-x*S,5),round(w,5),round(h,5),round(t,5),col,tag,b[8] if len(b)>8 else 0,0,a])
    for b in rows:
        if b[7]=='roofMesh':out.append(b);continue
        key=tuple(b[:7])+tuple(b[9:11])
        if key in seen:continue
        seen.add(key);out.append(b)
        x,y,z,w,h,t,col,tag=b[:8]
        if tag=='sill':
            a=b[10] if len(b)>10 else 0
            C,S=math.cos(a),math.sin(a)
            for p in openings.get(round(y*2),[]):
                dx=x-p[0];dz=z-p[2]
                if abs(dx)+abs(dz)>.28 or abs(p[1]-p[4]/2-y)>.08:continue
                vertical=w<t
                span=t if vertical else w
                u=dx*C-dz*S;v=dz*C+dx*S
                if vertical:u,v=v,u
                if abs(u)>.03 or abs(v)<.025 or abs(span-max(p[3],p[5]))>.22:continue
                height=p[4]
                sg=1 if v>0 else -1
                def casing(kind,U,V,Y,W,D,H,c):
                    add(b,kind,V if vertical else U,Y,U if vertical else V,D if vertical else W,H,W if vertical else D,c)
                # Recessed sash behind a three-sided precast surround. Leave shutters clear.
                for side in (-1,1):
                    casing('reveal',side*(span/2-.022),-.022*sg,height/2,.081,.217,height+.045,'#c7c1b6')
                casing('lintel',0,sg*.014,height+.035,span+.052,.266,.096,'#ddd8ce')
                casing('drip',0,sg*.108,-.038,span,.043,.039,'#746e65')
                break
        if tag in ('deck','slab','balcony','hood','canopy','eaves') and h<.36 and min(w,t)>.5:
            add(b,'soffit rebate',0,-h/2-.017,0,w-.06,.04,t-.06,'#918b82')
            add(b,'edge flashing',0,h*.26,0,w+.047,.054,t+.047,'#dad6cc' if tag not in ('eaves','hood') else '#716f6b')
        if tag in ('fascia','red band','portal','blue canopy','sign','shop sign','shop shade','attic brow'):
            add(b,'coping',0,h/2+.011,0,w+.082,.055,t+.093,'#827e78')
            if h>.25:add(b,'shadow gap',0,-h/2+.027,0,w+.012,.042,t+.016,'#484b50')
        if tag in ('flue','chimney','exhaust','roof flue','stair head','condenser','outlet') and h>.28:
            add(b,'flashing',0,-h*.23,0,w+.114,.115,t+.114,'#767474')
            if tag in ('stair head','condenser'):
                for j in range(4):add(b,'grille',0,(j-1.5)*h*.11,t*.5+.023,w*.64,h*.052,.06,'#57595a')
            elif h>.5:add(b,'vent gap',0,h*.42,0,w+.035,.083,t+.035,'#444648')
        if tag in ('column','pump','shop pier') and y-h/2<.35:
            add(b,'foot',0,.19-h/2,0,w+.118,.38,t+.118,'#888884')
    return out
def generate(path):
 m=json.loads(gzip.decompress((path/'input.json.gz').read_bytes()))
 if m['osm'] in ('osm_38004420',) or m['studio'].get('fit',{}).get('family')=='tower' and m['studio'].get('address') in [38,40,42]:
    from tower93 import tower
    m['boxes']=tower(m)
 else:m['boxes']=details(m['boxes'])
 return m
if __name__=='__main__':
 from tower_asset import export
 p=Path(__file__).parent
 dest=Path(sys.argv[1]) if len(sys.argv)>1 else p.parent/'rebuilt'
 dest.mkdir(exist_ok=True,parents=True)
 m=generate(p)
 export(dest/m['asset']['name'],m['boxes'])
