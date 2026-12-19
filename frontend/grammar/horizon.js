import * as THREE from "three";

// Bake a seamless panorama and a repeating meadow once. No cloud meshes,
// shadow casters, animation loop or extra render pass.
let textures;
function bake() {
  let seed = 49;
  function random() {
    seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function context(w,h) {
    const canvas = document.createElement("canvas");
    canvas.width=w; canvas.height=h;
    return canvas.getContext("2d");
  }
  const w=3072, h=256;
  const span=w/2, clouds=context(span,h);
  // A repeating half-sky lets the clouds travel continuously across midnight.
  // Rounded cumulus caps, a shaded body and a flat, softly lit underside.
  for(let i=0;i<17;i++) {
    const x=(i+random()*.6)*span/17;
    const y=h-30-random()*65;
    const r=10+random()*17;
    const puffs=[[-1.42,.49],[-.82,.82],[0,1.1],[.78,.74],[1.33,.46]]
      .map(([dx,s])=>[dx*r, r*s*(.75+random()*.44)]);
    const cloud=clouds.createLinearGradient(0,y-r*2.35,0,y+3);
    cloud.addColorStop(0,"#ffffff");
    cloud.addColorStop(.55,"#fffdf5");
    cloud.addColorStop(1,"#dbe6ef");
    clouds.fillStyle=cloud;
    clouds.globalAlpha=.6+random()*.35;
    for(const offset of [-span,0,span]) {
      const centre=x+offset;
      clouds.beginPath();
      for(const [dx,size] of puffs) {
        clouds.moveTo(centre+dx+size,y-size);
        clouds.arc(centre+dx,y-size*.83,size,0,Math.PI*2);
      }
      clouds.moveTo(centre+2*r,y);
      clouds.ellipse(centre,y-r*.2,r*2.05,r*.39,0,0,Math.PI*2);
      clouds.fill();
    }
  }
  const sky=context(w,h/4);
  sky.translate(0,-3*h/4);
  for(const [height,color] of [[22,"#becfd6"],[13,"#abc2c6"],[6,"#9eb6b0"]]) {
    const waves=Array.from({length:7},(_,i)=>[Math.round(4*1.95**i),random()*6.28,1/(i+1)**1.55]);
    sky.beginPath();
    sky.moveTo(0,h);
    for(let x=0;x<=w;x++) {
      const ridge=waves.reduce((sum,[f,p,a])=>sum+a*Math.sin(x/w*Math.PI*2*f+p),0);
      sky.lineTo(x,h-height*(1+.48*ridge));
    }
    sky.lineTo(w,h);
    sky.fillStyle=color;
    sky.fill();
  }
  // A soft tree line masks the join between the valley floor and distant hills.
  for(let i=0;i<1450;i++) {
    const x=random()*w;
    const r=1+random()*2;
    sky.fillStyle=i%2 ? "#96afa6" : "#9ab2a7";
    sky.beginPath();
    sky.ellipse(x,h,r,r*(1+random()),0,0,Math.PI*2);
    sky.fill();
  }
  const grass=context(512,512);
  grass.fillStyle="#a5b38a";
  grass.fillRect(0,0,512,512);
  for(const size of [8,32,128,512]) {
    const noise=context(size,size);
    const pixels=noise.createImageData(size,size);
    for(let i=0;i<pixels.data.length;i+=4) {
      const tone=random()*100;
      pixels.data.set([117+tone,136+tone*.85,92+tone*.92,255],i);
    }
    noise.putImageData(pixels,0,0);
    grass.globalAlpha = size === 512 ? .27 : .19;
    grass.drawImage(noise.canvas,0,0,512,512);
  }
  const cloudMap=new THREE.CanvasTexture(clouds.canvas);
  cloudMap.wrapS=THREE.RepeatWrapping;
  const panorama=new THREE.CanvasTexture(sky.canvas);
  panorama.wrapS=THREE.RepeatWrapping;
  const meadow=new THREE.CanvasTexture(grass.canvas);
  meadow.wrapS=meadow.wrapT=THREE.RepeatWrapping;
  const pixels=clouds.getImageData(0,0,span,h).data;
  const hills=sky.getImageData(0,0,w,h/4).data;
  function clearSky(direction,drift){
    if(direction.y<=0)return 0;
    const u=Math.atan2(direction.x,-direction.z)/(2*Math.PI)+.5;
    const x=Math.floor(span*(2*u+drift+1))%span;
    const y=Math.max(0,Math.floor(h*(1-2*direction.y)));
    const ridge=(y-3*h/4)*w+Math.floor(w*u)%w;
    return pixels[4*(y*span+x)+3]<64 && !(ridge>=0 && hills[4*ridge+3]>64) ? 1 : 0;
  }
  return {panorama,cloudMap,meadow,clearSky};
}

export function horizon() {
  const {panorama,cloudMap,meadow,clearSky}=textures ??= bake();
  // Draw only at clear depth. The perspective ground remains fixed in world
  // space while the sky follows the orbit, including in high-resolution PNGs.
  const material=new THREE.ShaderMaterial({
    depthWrite:false, toneMapped:false,
    uniforms:{cloudMap:{value:cloudMap},drift:{value:0},clearSun:{value:0},lightDir:{value:new THREE.Vector3(0,1,0)},moon:{value:0},night:{value:0},panorama:{value:panorama},meadow:{value:meadow},warmth:{value:0}},
    vertexShader:`
      varying vec3 ray;
      void main(){
        ray=vec3(position.x/projectionMatrix[0][0],position.y/projectionMatrix[1][1],-1.)*mat3(viewMatrix);
        gl_Position=vec4(position.xy,1.,1.);
      }`,
    fragmentShader:`
      uniform sampler2D panorama, cloudMap, meadow;
      uniform float drift;
      uniform float warmth, night, moon, clearSun;
      float crater(vec2 p,float radius){
        return 1.-smoothstep(radius-.04,radius,length(p));
      }
      vec3 lunarSurface(vec2 p){
        vec3 cream=mix(vec3(1.,.96,.79),vec3(.84,.88,1.),smoothstep(-.55,.65,p.x-p.y));
        float shade=smoothstep(.86,.91,length(p+vec2(.17,-.09)));
        float pits=crater(p-vec2(-.43,.21),.21)+crater(p-vec2(-.15,.42),.09)
                  +crater(p-vec2(.26,-.38),.16)+crater(p-vec2(-.44,-.45),.09);
        return mix(cream,vec3(.54,.65,.87),.72*shade+.52*pits);
      }
      uniform vec3 lightDir;
      varying vec3 ray;
      void main(){
        vec3 dir=normalize(ray);
        vec3 color;
        float clear=0.;
        if(dir.y>0.){
          float u=atan(dir.x,-dir.z)*.15915494+.5;
          float v=min(1.,dir.y*2.);
          vec4 cloud=texture2D(cloudMap,vec2(2.*u+drift,v));
          vec4 hills=texture2D(panorama,vec2(u,v*4.));
          clear=1.-smoothstep(.02,.48,max(cloud.a,hills.a));
          vec3 sky=mix(vec3(.933,.945,.91),vec3(.675,.827,.925),min(1.,v/.4));
          sky=mix(sky,vec3(.467,.686,.878),max(0.,(v-.4)/.6));
          color=mix(mix(sky,cloud.rgb,cloud.a),hills.rgb,hills.a);
        }else{
          float depth=max(.01,cameraPosition.y+.25)/max(.0001,-dir.y);
          vec2 pos=cameraPosition.xz+depth*dir.xz;
          color=texture2D(meadow,pos/115.).rgb;
          float haze=1.-smoothstep(.0,.36,-dir.y);
          color=mix(color,vec3(.605,.695,.655),haze);
        }
        color*=mix(vec3(1.),vec3(1.05,.86,.74),warmth);
        vec3 dusk=color*vec3(.11,.16,.29);
        if(night>0. && dir.y>0.){
          dusk=mix(dusk,vec3(.025,.046,.115),smoothstep(.0,.48,dir.y));
          vec2 cell=vec2(atan(dir.x,-dir.z),asin(dir.y))*94.;
          float seed=fract(sin(dot(floor(cell),vec2(12.99,78.23)))*43758.54);
          dusk+=clear*step(.974,seed)*smoothstep(.055,.24,dir.y)*(.7-.7*smoothstep(.02,.16,length(fract(cell)-.5)));
        }
        color=mix(color,dusk,night);
        if(clear>0.){
          vec3 background=color;
          float r=length(dir-lightDir);
          float disc=1.-smoothstep(.019,.021,r);
          if(moon>.5){
            color+=vec3(.42,.62,1.)*.32/(1.+r*r*240.);
            if(disc>0.){
              vec3 right=normalize(cross(lightDir,vec3(0.,1.,0.)));
              vec2 uv=vec2(dot(dir,right),dot(dir,cross(right,lightDir)))/.02;
              color=mix(color,lunarSurface(uv),disc);
            }
          }else{
            vec3 gold=vec3(1.,.79,.44);
            color+=gold*(.13+.20*clearSun)/(1.+r*r*240.);
            color=mix(color,vec3(1.),disc);
          }
          color=mix(background,color,clear);
        }
        gl_FragColor=vec4(color,1.);
      }`,
  });
  const mesh=new THREE.Mesh(new THREE.PlaneGeometry(2,2),material);
  mesh.setLightDirection=(direction,time)=>{
    const drift=material.uniforms.drift.value=time/24;
    material.uniforms.lightDir.value.copy(direction);
    material.uniforms.clearSun.value=clearSky(direction,drift);
  };
  mesh.frustumCulled=false;
  mesh.renderOrder=999;
  return mesh;
}
