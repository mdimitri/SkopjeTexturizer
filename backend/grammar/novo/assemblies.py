"""Fit surveyed joinery and rail modules to the library's new wall slots."""
def detail(block, design, custom_joinery=False):
    style=design["assembly"]
    colors=design["colors"]
    lengths={f.index:f.length for f in block.facades}
    result=[]
    elements=block.facade_elements
    for i,e in enumerate(elements):
        result.append(e)
        if not e.rectangular or e.mount!="facade" or not e.model_id.startswith("grid-"):
            continue
        length=lengths[e.facade_index]
        room=2*min(e.u,1-e.u)*length
        width=min(e.width,room-.04)
        if width<.42:continue
        ordinal=round(e.u*length/max(1,style["bay"]))+e.facade_index
        offset=e.surface_offset_m or 0
        def trim(tag,x,y,w,h,d,z,rgb):
            if min(w,h,d)<=.001 or abs(x)+w/2>room/2+.001:return
            if not h/2<=e.v*block.height+y<=block.height-h/2:return
            result.append(e.model_copy(update=dict(
                id=f"{e.id}-novo-{tag}",model_id="novo."+tag,category="Trim",family="trim",
                u=e.u+x/length,v=e.v+y/block.height,width=w,height=h,depth=d,
                surface_offset_m=offset+z,color_rgb=rgb)))
        if e.family=="window" and not custom_joinery:
            # Only the standard grammar's frame/insert pair. Leave user kits intact.
            if i+1>=len(elements):continue
            pane=elements[i+1]
            if (pane.category!="Trim" or pane.facade_index!=e.facade_index or
                abs(pane.u-e.u)*length>.05 or abs(pane.v-e.v)*block.height>.15 or
                pane.height<e.height*.6 or pane.width<width*.55):continue
            if style["glass"]:
                pane.color_rgb=style["glass"][(ordinal+round(e.v*block.levels))%len(style["glass"])]
            frame=min(.1,max(.04,style["frame"]))
            inset=min(.21,max(.08,style["reveal"]))
            for sign in (-1,1):
                trim("reveal"+str(sign),sign*(width-frame)/2,0,frame,e.height,inset,0,style["reveal_color"])
            trim("header",0,e.height/2-frame/2,width,frame,inset,0,style["sill_color"])
            # Existing twin-window dividers take precedence.
            following=elements[i+2:i+4]
            if not any(t.facade_index==e.facade_index and t.category=="Trim" and
                       t.width<.12 and t.height>e.height*.55 and abs(t.v-e.v)<.001 for t in following):
                n=min(6,max(1,round(width*style["divisions"]/max(.5,style["pane_width"]))))
                for j in range(1,n):
                    trim(f"mullion{j}",width*(j/n-.5),0,frame,e.height-.06,.05,e.depth+.012,colors["frame"])
        elif e.category=="Balcony" and .65<e.height<1.45 and style["bar"] and width>1:
            # Reuse the bay's deck. The rail and bar section stay constant on wide returns.
            rail=min(.09,max(.035,style["rail"]))
            bar=min(.065,max(.025,style["bar"]))
            h=min(e.height-.22,max(.36,style["bar_height"]))
            gaps=max(3,round(width/max(.14,min(.42,style["bay"]/max(4,style["bars_per_bay"]-1)))))
            top=e.height/2
            front=max(0,e.depth-.1)
            for j in range(gaps+1):
                trim(f"bar{j}",(width-.12)*(j/gaps-.5),top-h/2,bar,h,bar,front,colors["rail"])
            trim("handrail",0,top,width,rail,.075,front-.01,colors["rail"])
            if style["infills"]:e.color_rgb=style["infills"][ordinal%len(style["infills"])]
            e.v-=h/(2*block.height)
            e.height-=h
    block.facade_elements=result
