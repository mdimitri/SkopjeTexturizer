// A document always addresses one survey store. A switch opens the other
// set of surveys in the same window and discards stale IDs and image URLs.
export const pilotAtlas=new URLSearchParams(location.search).get("pilot")==="500";
export const atlasPath=pilotAtlas?"/pilot/atlas/":"/atlas/";
