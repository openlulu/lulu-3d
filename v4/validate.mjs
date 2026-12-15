import fs from 'node:fs'
import v from 'gltf-validator'
for(let id of ['Lulu44']){
 let {issues}=await v.validateBytes(new Uint8Array(fs.readFileSync(id+'.glb')))
 console.log(id,issues.numErrors,issues.numWarnings,issues.messages.slice(0,2))
 fs.writeFileSync(id+'-validator.json',JSON.stringify(issues,null,2))
 if(issues.numErrors || issues.numWarnings)process.exitCode=1
}
