const fs=require("fs"),v=require("../learning-500/complex/validation/node_modules/gltf-validator");
const path=__dirname+"/round4/trial/new/";
(async()=>{let errors=0,warnings=0,n=0;
for(const f of fs.readdirSync(path).filter(x=>x.endsWith(".glb"))){
const r=await v.validateBytes(new Uint8Array(fs.readFileSync(path+f)));
errors+=r.issues.numErrors;warnings+=r.issues.numWarnings;n++;
}
console.log({n,errors,warnings,path});})();
