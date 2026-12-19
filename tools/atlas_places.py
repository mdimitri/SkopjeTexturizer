"""Refresh the optional local place/address index from an OSM PBF using pyosmium."""
import json
from pathlib import Path
import sys
import osmium


def extract(source):
    places=[]
    addresses=[]
    tag_filter=osmium.filter.KeyFilter("place","addr:housenumber")
    for el in osmium.FileProcessor(source).with_locations().with_filter(tag_filter):
        tags=el.tags
        kind=tags.get("place")
        name=tags.get("name")
        if el.is_node():
            lat,lon=el.location.lat,el.location.lon
            if not (41.94<lat<42.06 and 21.33<lon<21.55):
                continue
            if kind in ("neighbourhood","quarter","suburb") and name:
                places.append(dict(kind=kind,name=name,id="node/"+str(el.id),point=[lon,lat]))
            if tags.get("addr:housenumber"):
                addresses.append([lon,lat,tags.get("addr:street",""),tags.get("addr:housenumber"),el.id])
        elif el.is_way() and kind in ("neighbourhood","quarter","suburb") and name and el.is_closed():
            poly=[[n.lon,n.lat] for n in el.nodes]
            if poly and 41.94<poly[0][1]<42.06 and 21.33<poly[0][0]<21.55:
                places.append(dict(kind=kind,name=name,id="way/"+str(el.id),polygon=poly))
    result=dict(source="© OpenStreetMap contributors · ODbL · via Geofabrik",places=places,addresses=addresses)
    dest=Path("cache/osm/skopje_places.json")
    dest.with_suffix(".tmp").write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    dest.with_suffix(".tmp").replace(dest)
    print(len(places),"places,",len(addresses),"address nodes,",sum("polygon" in p for p in places),"boundaries")


if __name__=="__main__":
    extract(sys.argv[1])
