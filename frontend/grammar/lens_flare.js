import * as THREE from "three";

// Batch the glare and aperture reflections in one transparent draw. Distances
// run along the optical axis from the sun (0) through the image centre (1).
export function installFlare(scene, sky) {
  const elements=[
    // distance, radius / image height, profile, RGB
    [0,.28,0,1,.76,.44],
    [.54,.029,1,.23,.10,.035],
    [.78,.014,1,.15,.25,.19],
    [1.12,.033,1,.055,.14,.16],
    [1.38,.064,1,.055,.17,.13],
    [1.64,.022,1,.18,.10,.035],
    [1.91,.132,2,.19,.12,.08],
  ];
  const geometry=new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(2,2));
  geometry.instanceCount=elements.length;
  for(const [name,start] of [["lens",0],["tint",3]]){
    const values=elements.flatMap(e=>e.slice(start,start+3));
    geometry.setAttribute(name,new THREE.InstancedBufferAttribute(new Float32Array(values),3));
  }
  const sample=new THREE.FramebufferTexture(8,8);
  const position=new THREE.Vector2(), size=new THREE.Vector2(), direction=new THREE.Vector3();
  const uniforms={source:{value:new THREE.Vector2()},aspect:{value:1},sunPatch:{value:sample}};
  const material=new THREE.ShaderMaterial({
    uniforms,transparent:true,depthTest:false,depthWrite:false,toneMapped:false,
    blending:THREE.AdditiveBlending,
    vertexShader:`
      attribute vec3 lens,tint;
      uniform vec2 source;
      uniform float aspect;
      uniform sampler2D sunPatch;
      varying vec2 p;
      varying vec3 energy;
      varying float profile;
      void main(){
        // Only the visible white solar disc drives the effect. The depth-tested
        // scene has already covered it wherever architecture blocks the light.
        float visibility=0.;
        for(int i=0;i<4;i++){
          vec2 uv=vec2(float(i%2),float(i/2))*.5+.25;
          visibility+=.25*smoothstep(.94,.995,texture2D(sunPatch,uv).b);
        }
        visibility*=1.-smoothstep(.88,1.,max(abs(source.x),abs(source.y)));
        energy=tint*visibility;
        profile=lens.z;
        p=position.xy;
        gl_Position=vec4(source*(1.-lens.x)+p*lens.y*2.*vec2(1./aspect,1.),0.,1.);
      }`,
    fragmentShader:`
      varying vec2 p;
      varying vec3 energy;
      varying float profile;
      void main(){
        float r=length(p);
        if(r>=1.)discard;
        vec3 light;
        if(profile<.5){
          float beam=exp(-abs(p.y)*155.)*.64;
          float spokes=pow(abs(cos(4.*atan(p.y,p.x))),30.);
          float haze=.42/(1.+r*r*14.);
          light=energy*(haze+beam+.4*spokes*exp(-r*5.))*(1.-smoothstep(.25,1.,r));
        }else if(profile<1.5){
          vec2 q=abs(p);
          float d=max(q.y,dot(q,vec2(.866,.5)));
          light=energy*(1.-smoothstep(.68,.86,d))*(.48+.52*d);
        }else{
          vec3 ring=(r-vec3(.86,.81,.76))*22.;
          light=energy*(exp(-ring*ring)+.15*(1.-r));
        }
        gl_FragColor=vec4(light,1.);
      }`,
  });
  const mesh=new THREE.Mesh(geometry,material);
  mesh.name="Camera flare";
  mesh.frustumCulled=false;
  mesh.renderOrder=1100;
  mesh.raycast=()=>{};
  const sun=sky.material.uniforms;
  scene.onBeforeRender=(renderer,world,camera)=>{
    mesh.visible=false;
    if(!sky.visible || sun.moon.value || !sun.clearSun.value)return;
    direction.copy(sun.lightDir.value).transformDirection(camera.matrixWorldInverse);
    if(direction.z>=0)return;
    direction.applyMatrix4(camera.projectionMatrix);
    if(Math.max(Math.abs(direction.x),Math.abs(direction.y))>=1)return;
    renderer.getDrawingBufferSize(size);
    const x=Math.floor((direction.x+1)*size.x/2)-4;
    const y=Math.floor((direction.y+1)*size.y/2)-4;
    if(x<0 || y<0 || x+8>size.x || y+8>size.y)return;
    uniforms.source.value.set(direction.x,direction.y);
    uniforms.aspect.value=size.x/size.y;
    position.set(x,y);
    mesh.visible=true;
  };
  mesh.onBeforeRender=renderer=>renderer.copyFramebufferToTexture(sample,position);
  material.addEventListener("dispose",()=>sample.dispose());
  scene.add(mesh);
}
