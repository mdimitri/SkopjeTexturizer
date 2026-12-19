"""Generate oriented masses, openings, inhabited recesses and roof steps in local metres."""
import math


def facade(block,face,width,pitch,levels,lod,start=0.):
    cells = face["program"]
    height = pitch*levels
    x0 = start
    for cell in cells:
        w = width*cell["fraction"]
        x = x0+w/2
        x0 += w
        if w<.45:
            continue
        wall = "#a36b54" if face["brick"] else cell.get("paint",cell["color"])
        role = cell["kind"]
        depth = cell["plane"]
        balcony = role in ("balcony","loggia") and w>=1.55
        span = min(1.75,face["recess"],w*.48) if balcony else 0
        if role=="loggia":
            depth=max(0.,depth-span*.65)
        span = min(w*.48,cell.get("deckDepth",span)) if balcony else 0.
        roof_scale=face.get("roofScale",1.)
        # The footprint forms the innermost wall. Recesses have real side returns.
        z = depth+.22
        retreat = min(max(0,-cell["roof"])*.66,depth)*roof_scale
        crown = max(0,cell["roof"])*roof_scale
        slope = max(-.28,min(.28,cell["slope"])) if cell["support"].get("slope",0)>=2 else 0.
        slope *= roof_scale
        lift = abs(slope)*w/2
        top = height+crown+lift
        front = z-retreat
        if depth>.05:
            # Keep the collision core behind the recessed ground-floor wall.
            inset=min(depth,cell.get("portal",0.))
            if inset>0:
                if depth-inset>.01:
                    block(x,pitch/2,(depth-inset)/2,w,pitch,depth-inset,wall,"structure")
                if levels>2:
                    block(x,height/2,depth/2,w,height-2*pitch,depth,wall,"structure")
            else:
                block(x,(height-pitch)/2,depth/2,w,max(.01,height-pitch),depth,wall,"structure")
        block(x,top-.10,front/2,w,.20,front+.16,wall,"roof")
        block(x,top+.11,front/2,w*math.hypot(1,slope)+.09,.22,front+.46,
              "#64696a","roof",math.atan(slope))
        if lift>.03:
            for i in range(6):
                d = lift+slope*w*((i+.5)/6-.5)
                block(x+w*((i+.5)/6-.5),height+crown+d/2,front/2,w/6,d,front,wall,"roof")
        if crown>.01:
            block(x,height+crown/2,front/2,w,crown,front,wall,"roof")
        if retreat>.12:
            block(x,height-pitch,front+retreat/2,w,.19,retreat+.25,"#b8b6af","roof")
            block(x,height-pitch+.95,z,w,.065,.09,"#464744","rail")
        for floor in range(levels):
            y = floor*pitch
            p = front if floor==levels-1 else z
            if floor==0 and cell.get("portal"):
                p=max(.20,p-cell["portal"])
                for side in (-1,1):
                    block(x+side*(w/2-.095),pitch/2,(p+z)/2,.19,pitch,z-p+.08,wall,"return")
                block(x,pitch-.10,(p+z)/2,w,.20,z-p+.08,wall,"soffit")
            tone=cell.get("upper",wall) if floor==levels-1 and not face["brick"] else wall
            block(x,y+pitch/2,p/2,w,pitch,p,tone,"wall")
            if floor==0 and cell.get("entry") and w>=1.55:
                door=cell["entry"]
                a=min(w-.32,max(1.1,door["width"]))
                cx=x+max(-(w-a)/2,min((w-a)/2,(door["center"]-.5)*w))
                h=min(2.48,pitch-.25)
                block(cx,h/2,p+.05,a,h,.13,"#36464c","entry")
                for q in (-.5,0,.5):
                    block(cx+q*a,h/2,p+.14,.077,h,.14,"#d1ccc1","frame")
                block(cx,h+.10,p+.48,a+.24,.14,1.12,"#878884","canopy")
                block(cx,.07,p+.32,a+.13,.14,.72,"#98958e","step")
                continue
            if cell.get("lintelViews",0)>=2 and cell["lintel"]!=tone:
                block(x,y+pitch*.91,p+.025,w,pitch*.17,.08,cell["lintel"],"band")
            if role=="pier":
                continue
            observed=[int(i) for i in cell["slabs"] if int(i)>0]
            supported=not observed or len(observed)<3 or min(observed)-1<=floor<=max(observed)+1
            deck = balcony and floor>0 and supported
            slab = cell["slabs"].get(str(floor),{})
            closed = deck and (slab.get("state")=="enclosed" or (cell.get("screen") and slab.get("state","unknown")=="unknown"))
            count = 1 if deck else min(3,max(1,cell["counts"],round(w/2.95)))
            if not deck:
                count=cell.get("openings",count)
            bay = w/count
            for col in range(count):
                u = x+bay*(col-(count-1)/2)
                glass = bay*(.77 if deck else cell.get("span",face["span"]))
                h = pitch*(.73 if deck else cell.get('glassHeight',.52))
                cy = y+pitch*(.435 if deck else cell.get('glassCenter',.535))
                block(u,cy,p+.025,glass,h,.08,cell.get("glass","#4c4e4d"),"window")
                if not lod:
                    for side in (-1,1):
                        block(u+side*glass*.5,cy,p+.10,.07,h,.19,"#dedbd0","frame")
                    block(u,cy,p+.095,.06,h,.13,"#d1cdc0","frame")
                    block(u,cy-h/2,p+.11,glass+.12,.105,.25,"#c1bdb5","sill")
                    block(u,cy+h/2,p+.10,glass+.12,.11,.21,wall,"lintel")
            if deck:
                dy = y+pitch*max(-.18,min(.18,slab.get("phase",0)+cell.get("slabOffset",0.)))
                edge = p+span
                block(x,dy+.09,p+span/2,w,.18,span+.16,cell.get("lintel","#bbb7af"),"slab")
                block(x,dy+.49,edge,w,.68,.12,cell.get("apron",wall),"parapet")
                block(x,dy+1.09,edge,w,.065,.09,"#4c5151","rail")
                for side in (-1,1):
                    block(x+side*(w/2-.07),dy+.55,p+span/2,.14,.94,span,wall,"return")
                if closed:
                    block(x,y+pitch*.64,edge,w-.14,pitch*.64,.09,"#57676f","window")
                if not lod:
                    for i in range(5):
                        block(x+w*(i-2)*.24,dy+.95,edge,.035,.28,.05,"#505555","rail")
                if floor==levels-1 and cell.get("hood"):
                    block(x,y+pitch-.12,p+span/2,w,.18,span+.18,wall,"soffit")
            if role=="loggia":
                for sign in (-1,1):
                    block(x+sign*(w/2-.09),y+pitch/2,p+span/2,.18,pitch,span,wall,"return")
