/* Execute DMM 2.3.0's production critical-path predicate (types erased only). */
const fs=require('node:fs');const vm=require('node:vm');const crypto=require('node:crypto');
const source=fs.readFileSync('assets/v43_reference/dmm_v2.3.0/packages/hero-parser/src/detect-hero.ts','utf8');
const snippet=source.slice(source.indexOf('const CRITICAL_GAME_PATHS'),source.indexOf('export function resolveDetectedHeroLabel')).replaceAll(': string[]','');
const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const output={source:'deadlock-mod-manager/deadlock-mod-manager v2.3.0 packages/hero-parser/src/detect-hero.ts',source_sha256:crypto.createHash('sha256').update(source).digest('hex')};
for(const [key,paths] of Object.entries(input)) {const criticalPaths=Array.from(vm.runInNewContext(snippet+'\nfindCriticalPaths(paths)',{paths}));output[key]={usesCriticalPaths:criticalPaths.length>0,criticalPaths};}
fs.writeFileSync(process.argv[3],JSON.stringify(output,null,2));console.log(JSON.stringify(output));
