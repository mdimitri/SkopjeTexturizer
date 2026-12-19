const fs=require('fs'),path=require('path'),v=require(path.resolve('work/learning-500/complex/validation/node_modules/gltf-validator'));
(async()=>{
 for(const root of process.argv.slice(2)){
  const report=[];
  for(const name of fs.readdirSync(root).filter(n=>n.startsWith('osm_'))){
    const x=await v.validateBytes(new Uint8Array(fs.readFileSync(path.join(root,name,name+'.glb'))));
    report.push([name,x.issues.numErrors,x.issues.numWarnings]);
  }
  console.log(root,report.length,report.filter(a=>a[1]||a[2]));
  if(!report.length||report.some(a=>a[1]||a[2]))throw Error('check failed');
  fs.writeFileSync(path.join(root,'validation.json'),JSON.stringify(report))
 }
})();
