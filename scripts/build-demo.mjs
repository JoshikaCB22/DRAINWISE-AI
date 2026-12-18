import {build} from 'esbuild'
import {mkdir, writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'

const bundle=await build({
 entryPoints:['ui/offline.jsx'],bundle:true,minify:true,write:false,
 outdir:'dist',legalComments:'inline',define:{'process.env.NODE_ENV':'"production"'}
})
const read=ext=>bundle.outputFiles.find(f=>f.path.endsWith(ext)).text
const html=`<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Drainwise AI · Offline demonstration</title>
<style>body{margin:0}${read('.css').replace(/<\/style/gi,'<\\/style')}</style></head>
<body><div id="root"></div><script>${read('.js').replace(/<\/script/gi,'<\\/script')}</script></body></html>`
await mkdir('dist',{recursive:true})
const path=resolve('dist/Drainwise-demo.html')
await writeFile(path,html)
console.log('Open',path)
