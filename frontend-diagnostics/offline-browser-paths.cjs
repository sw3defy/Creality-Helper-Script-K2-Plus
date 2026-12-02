'use strict'

// Browser transport fixture. All write paths terminate in Playwright. This
// script accepts only local asset directories and a local browser executable.
const assert = require('node:assert/strict')
const path = require('node:path')
const fs = require('node:fs/promises')
const { createRequire } = require('node:module')

const [, , workspaceArg, executablePath] = process.argv
if (!workspaceArg || !executablePath) throw new Error('Expected the asset workspace and browser executable')
const workspace = path.resolve(workspaceArg)
const { chromium } = createRequire(path.join(workspace, 'package.json'))('playwright-core')
const origin = 'http://isolated-frontend.invalid'
const pixel = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aL5sAAAAASUVORK5CYII=', 'base64')

async function exercise(browser, name) {
  const context = await browser.newContext({serviceWorkers:'block'})
  const assets = path.join(workspace, name)
  let uploaded = 0
  let commandDispatch = 0
  let session = null
  let settings
  try {
    await context.routeWebSocket('**/*', socket => {
      if (socket.url() !== 'ws://isolated-frontend.invalid/websocket') return socket.close()
      socket.onMessage(raw => {
        const request = JSON.parse(raw)
        const reply = (result, error) => socket.send(JSON.stringify({
          jsonrpc:'2.0', id:request.id, ...(error ? {error} : {result}),
        }))
        if (request.method === 'server.connection.identify' &&
            request.params?.access_token === 'synthetic-only') {
          session = socket
          reply({ready:true})
        } else if (session !== socket) {
          reply(null, {code:401})
        } else if (request.method === 'printer.gcode.script' && request.params?.script === 'TEST_FIXTURE P=7') {
          commandDispatch++
          reply('ok')
        } else {
          reply(null, {code:-32601})
        }
      })
    })
    await context.route('**/*', async route => {
      const request = route.request()
      const url = new URL(request.url())
      if (url.origin !== origin) return route.abort()
      if (url.pathname === '/server/files/gcodes/.thumbs/fixture.png') {
        return route.fulfill({contentType:'image/png', body:pixel})
      }
      if (url.pathname === '/server/database/item') {
        if (request.method() === 'POST') settings = request.postDataJSON().value
        return route.fulfill({json:{result:{value:settings}}})
      }
      if (url.pathname === '/server/files/upload' && request.method() === 'POST') {
        assert.match(request.postData(), /filename="fixture\.gcode"/)
        assert.match(request.postData(), /; fixture only/)
        uploaded++
        session?.send(JSON.stringify({jsonrpc:'2.0', method:'notify_filelist_changed',
          params:[{action:'create_file', item:{root:'gcodes', path:'fixture.gcode'}}]}))
        return route.fulfill({status:201, json:{result:{item:{path:'fixture.gcode'}}}})
      }
      if (request.method() !== 'GET' || /^\/(server|printer|machine|access)\//.test(url.pathname)) {
        return route.abort()
      }
      const file = path.resolve(assets, '.' + decodeURIComponent(url.pathname))
      if (file !== assets && !file.startsWith(assets + path.sep)) return route.abort()
      const candidate = file === assets ? path.join(assets, 'index.html') : file
      try {
        await fs.access(candidate)
      } catch {
        return route.fulfill({status:404})
      }
      return route.fulfill({path:candidate, contentType:path.extname(candidate) === '.js' ?
        'text/javascript' : undefined})
    })
    const page = await context.newPage()
    await page.goto(origin, {waitUntil:'domcontentloaded'})
    const result = await page.evaluate(async () => {
      const socket = new WebSocket('ws://' + location.host + '/websocket')
      await new Promise((resolve, reject) => {
        socket.onopen = resolve
        socket.onerror = reject
      })
      const requests = new Map()
      const notification = new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error('File notification not received')), 3000)
        socket.onmessage = ({data}) => {
          const message = JSON.parse(data)
          if (message.method === 'notify_filelist_changed') {
            clearTimeout(timer)
            resolve(message.params[0].item.path)
          }
          requests.get(message.id)?.(message)
        }
      })
      const rpc = (id, method, params) => new Promise(resolve => {
        requests.set(id, resolve)
        socket.send(JSON.stringify({jsonrpc:'2.0', id, method, params}))
      })
      const command = {script:'TEST_FIXTURE P=7'}
      const refused = await rpc(1, 'printer.gcode.script', command)
      const identified = await rpc(2, 'server.connection.identify', {access_token:'synthetic-only'})
      const delivered = await rpc(3, 'printer.gcode.script', command)
      await fetch('/server/database/item', {method:'POST',
        headers:{'content-type':'application/json'}, body:JSON.stringify({
          namespace:'fixture', key:'preferences', value:{macroGroup:'fixture'},
        })})
      const file = new FormData()
      file.append('file', new File(['; fixture only\n'], 'fixture.gcode', {type:'text/plain'}))
      const upload = await fetch('/server/files/upload', {method:'POST', body:file})
      const image = new Image()
      image.src = '/server/files/gcodes/.thumbs/fixture.png'
      await image.decode()
      socket.close()
      return {unauthorized:refused.error.code, identified:identified.result.ready,
        command:delivered.result, upload:upload.status, notified:await notification,
        thumbnail:[image.naturalWidth, image.naturalHeight]}
    })
    await page.reload({waitUntil:'domcontentloaded'})
    const persisted = await page.evaluate(async () => (
      await (await fetch('/server/database/item?namespace=fixture&key=preferences')).json()
    ).result.value)
    assert.deepEqual(result, {unauthorized:401, identified:true, command:'ok',
      upload:201, notified:'fixture.gcode', thumbnail:[1, 1]})
    assert.deepEqual(persisted, {macroGroup:'fixture'})
    assert.equal(uploaded, 1)
    assert.equal(commandDispatch, 1)
    return {name, ...result, settingsAfterReload:true, commandDispatch}
  } finally {
    await context.close()
  }
}

async function main() {
  const browser = await chromium.launch({executablePath, headless:true})
  try {
    for (const name of ['fluidd', 'mainsail']) console.log(JSON.stringify(await exercise(browser, name)))
  } finally {
    await browser.close()
  }
}

main().catch(error => {
  console.error(error.message)
  process.exitCode = 1
})
