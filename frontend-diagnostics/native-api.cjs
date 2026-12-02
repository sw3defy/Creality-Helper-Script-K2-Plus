'use strict'

const { httpRead } = require('./read-policy.cjs')

const origin = new URL(process.argv[2])
if (origin.protocol !== 'http:' || origin.pathname !== '/' ||
    origin.username || origin.password || origin.search || origin.hash) {
  throw new Error('Expected the direct native HTTP origin')
}

async function get(route, params = {}) {
  const url = new URL(route, origin)
  for (const [key, value] of Object.entries(params)) url.searchParams.set(key, value)
  if (!httpRead('GET', url)) throw new Error('The diagnostic refused the requested read')
  const response = await fetch(url, {redirect:'error', signal:AbortSignal.timeout(6000)})
  const data = await response.json().catch(() => undefined)
  return { status:response.status, result:data?.result }
}

async function main() {
  const routes = [
    ['/server/info', {}, r => ({version:r.api_version_string, klippy:r.klippy_state})],
    ['/access/info', {}, r => ({loginRequired:r.login_required, trusted:r.trusted})],
    ['/access/user', {}, r => ({hasResult:Boolean(r)})],
    ['/access/users/list', {}, r => ({hasResult:Boolean(r)})],
    ['/server/history/list', {limit:'1'}, r => ({returned:r.jobs?.length})],
    ['/server/history/totals', {}, r => ({hasResult:Boolean(r)})],
    ['/server/webcams/list', {}, r => ({webcams:r.webcams?.length})],
    ['/printer/gcode/help', {}, r => ({describedCommands:Object.values(r).filter(x=>typeof x==='string' && x.length>0).length})],
    ['/printer/objects/list', {}, r => {
      const all=(r.objects ?? []).filter(x=>/^gcode_macro /i.test(x))
      return {macros:all.length, hidden:all.filter(x=>/^gcode_macro _/i.test(x)).length}
    }],
    ['/printer/objects/query', {print_stats:'state',idle_timeout:'state'}, r => ({
      printState:r.status?.print_stats?.state, idleState:r.status?.idle_timeout?.state,
    })],
    ['/server/database/list', {}, r => ({
      fluidd:r.namespaces?.includes('fluidd'), mainsail:r.namespaces?.includes('mainsail'),
    })],
    ['/server/database/item', {namespace:'fluidd'}, r => ({hasValue:r.value !== undefined})],
    ['/server/database/item', {namespace:'mainsail'}, r => ({hasValue:r.value !== undefined})],
    ['/server/files/roots', {}, r => ({gcodes:r.some(root=>root.name==='gcodes')})],
  ]
  const output = []
  for (const [route, params, summarize] of routes) {
    try {
      const response = await get(route, params)
      output.push({ route, ...(params.namespace ? {namespace:params.namespace} : {}),
        status:response.status, detail:response.result ? summarize(response.result) : undefined })
    } catch (error) {
      output.push({route, status:error.name})
    }
  }
  const listing = await get('/server/files/list', {root:'gcodes'})
  output.push({route:'/server/files/list', status:listing.status, entries:listing.result?.length})
  const files = Array.isArray(listing.result) ? listing.result.slice(0, 12) : []
  const metadata = {}
  let thumbnails = 0
  for (const file of files) {
    if (typeof file.path !== 'string' || !/\.gcode$/i.test(file.path)) continue
    const response = await get('/server/files/metadata', {filename:file.path})
    metadata[response.status] = (metadata[response.status] ?? 0) + 1
    thumbnails += response.result?.thumbnails?.length ?? 0
  }
  output.push({route:'/server/files/metadata', checked:Object.values(metadata).reduce((a,b)=>a+b,0),
    byStatus:metadata, thumbnailReferences:thumbnails})
  console.log(JSON.stringify(output,null,2))
}

main().catch(error => {
  console.error(error.name)
  process.exitCode = 1
})
