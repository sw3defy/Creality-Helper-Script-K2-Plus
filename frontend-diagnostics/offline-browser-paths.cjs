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
const origin = 'http://isolated-frontend.invalid:14105'
const appWorkflow = process.argv[4] === '--app-upload'
const pixel = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aL5sAAAAASUVORK5CYII=', 'base64')

async function exercise(browser, name) {
  const context = await browser.newContext({serviceWorkers:'block'})
  const assets = path.join(workspace, name)
  let uploaded = 0
  let blockedPrintUpload = 0
  let commandDispatch = 0
  let metadataRequests = 0
  let session = null
  let settings
  const observedRoutes = new Set()
  const printerConfig = {
    virtual_sdcard:{path:'/fixture/gcodes'}, pause_resume:{}, display_status:{},
    'gcode_macro PAUSE':{}, 'gcode_macro RESUME':{}, 'gcode_macro CANCEL_PRINT':{},
  }
  const status = {
    webhooks:{state:'ready'}, print_stats:{state:'standby', filename:''},
    virtual_sdcard:{is_active:false, progress:0}, idle_timeout:{state:'Ready'},
    extruder:{temperature:24, target:0}, heater_bed:{temperature:24, target:0},
    pause_resume:{is_paused:false}, display_status:{progress:0, message:null},
    'gcode_macro PAUSE':{}, 'gcode_macro RESUME':{}, 'gcode_macro CANCEL_PRINT':{},
    configfile:{settings:printerConfig, config:printerConfig},
  }
  const root = {name:'gcodes', path:'/fixture/gcodes', permissions:'rw'}
  const item = {root:'gcodes', path:'fixture.gcode', modified:1700000000, size:15, permissions:'rw'}
  const standard = {
    'server.info':{api_version:[1,0,5], api_version_string:'1.0.5',
      klippy_connected:true, klippy_state:'ready', registered_directories:['gcodes'],
      components:['file_manager','database','webcam'], warnings:[], failed_components:[]},
    'server.config':{config:{file_manager:{}}}, 'server.files.roots':[root],
    'server.database.list':{namespaces:[]},
    'server.gcode_store':{gcode_store:[]}, 'server.temperature_store':{},
    'machine.system_info':{system_info:{}}, 'machine.proc_stats':{moonraker_stats:[]},
    'server.history.list':{jobs:[], count:0}, 'server.history.totals':{job_totals:{}, all_totals:[]},
    'server.webcams.list':{webcams:[]}, 'printer.info':{state:'ready', software_version:'fixture'},
    'printer.gcode.help':{TEST_FIXTURE:'Synthetic macro', PAUSE:'Fixture pause',
      RESUME:'Fixture resume', CANCEL_PRINT:'Fixture cancel'},
    'printer.objects.list':{objects:Object.keys(status)}, 'server.job_queue.status':{queued_jobs:[]},
    'server.announcements.list':{entries:[]},
  }
  try {
    await context.routeWebSocket('**/*', socket => {
      if (socket.url() !== origin.replace(/^http/, 'ws') + '/websocket') return socket.close()
      socket.onMessage(raw => {
        const request = JSON.parse(raw)
        if (appWorkflow && typeof request.method === 'string') observedRoutes.add(request.method)
        const reply = (result, error) => socket.send(JSON.stringify({
          jsonrpc:'2.0', id:request.id, ...(error ? {error} : {result}),
        }))
        if (appWorkflow) {
          if (request.method === 'server.connection.identify') {
            session = socket
            return reply({connection_id:1})
          }
          if (request.method === 'server.websocket.id') return reply({websocket_id:1})
          if (request.method === 'access.oneshot_token') return reply('fixture-upload-token')
          if (request.method === 'server.database.get_item' ||
              request.method === 'server.database.post_item') return reply({value:{}})
          if (['printer.objects.query', 'printer.objects.subscribe'].includes(request.method)) {
            return reply({eventtime:1, status})
          }
          if (request.method === 'server.files.list') return reply(uploaded ? [item] : [])
          if (request.method === 'server.files.get_directory') {
            return reply({root_info:root, disk_usage:{total:1000, free:900, used:100},
              dirs:[], files:uploaded ? [{...item, filename:item.path}] : []})
          }
          if (request.method === 'server.files.metadata') {
            metadataRequests++
            return reply({filename:item.path, size:item.size, modified:item.modified,
              thumbnails:[{width:1,height:1,size:pixel.length,relative_path:'.thumbs/fixture.png'}]})
          }
          if (request.method === 'printer.gcode.script' &&
              request.params?.script === 'TEST_FIXTURE P=7') {
            commandDispatch++
            return reply('ok')
          }
          if (standard[request.method]) return reply(standard[request.method])
          return reply(null, {code:-32601, message:'Unavailable in the isolated fixture'})
        }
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
      if (appWorkflow) observedRoutes.add(
        url.origin === origin ? request.method() + ' ' + url.pathname : 'external blocked')
      if (url.origin !== origin) return route.abort()
      if (url.pathname === '/server/files/gcodes/.thumbs/fixture.png') {
        return route.fulfill({contentType:'image/png', body:pixel})
      }
      if (appWorkflow && url.pathname === '/access/info') {
        return route.fulfill({json:{result:{login_required:false, trusted:true, registered:false}}})
      }
      if (appWorkflow && request.method() === 'GET') {
        const method = url.pathname.substring(1).replaceAll('/', '.')
        if (standard[method]) return route.fulfill({json:{result:standard[method]}})
        if (url.pathname === '/server/files/directory') {
          return route.fulfill({json:{result:{root_info:root,
            disk_usage:{total:1000, free:900, used:100}, dirs:[],
            files:uploaded ? [{...item, filename:item.path}] : []}}})
        }
      }
      if (url.pathname === '/server/database/item') {
        if (request.method() === 'POST') settings = request.postDataJSON().value
        return route.fulfill({json:{result:{value:settings}}})
      }
      if (url.pathname === '/server/files/upload' && request.method() === 'POST') {
        assert.match(request.postData(), /filename="fixture\.gcode"/)
        assert.match(request.postData(), /; fixture only/)
        if (/name="print"\r?\n\r?\n(?:true|1)/.test(request.postData())) {
          blockedPrintUpload++
          return route.fulfill({status:403, json:{error:{message:'Offline fixture refuses upload-and-print'}}})
        }
        uploaded++
        session?.send(JSON.stringify({jsonrpc:'2.0', method:'notify_filelist_changed',
          params:[{action:'create_file', item}]}))
        return route.fulfill({status:201, json:{result:{action:'create_file', item, print_started:false}}})
      }
      if (appWorkflow && request.method() === 'GET' &&
          /^\/(server|printer|machine|access)\//.test(url.pathname)) {
        return route.fulfill({status:404, json:{error:{message:'Resource absent from the offline fixture'}}})
      }
      if (request.method() !== 'GET' || /^\/(server|printer|machine|access)\//.test(url.pathname)) {
        return route.abort()
      }
      const file = path.resolve(assets, '.' + decodeURIComponent(url.pathname))
      if (file !== assets && !file.startsWith(assets + path.sep)) return route.abort()
      const candidate = file === assets || !path.extname(file) ? path.join(assets, 'index.html') : file
      try {
        await fs.access(candidate)
      } catch {
        return route.fulfill({status:404})
      }
      return route.fulfill({path:candidate, contentType:path.extname(candidate) === '.js' ?
        'text/javascript' : undefined})
    })
    const page = await context.newPage()
    const pageErrors = []
    if (appWorkflow) page.on('pageerror', error => pageErrors.push(error.message))
    if (appWorkflow) {
      await page.goto(origin + (name === 'fluidd' ? '/' : '/files'), {waitUntil:'domcontentloaded'})
      const fixtureFile = '; fixture only\n'
      try {
        if (name === 'fluidd') {
          await page.waitForFunction(() => /\bREADY\b/i.test(document.body.innerText),
            undefined, {timeout:14000})
          await page.evaluate(({filename, content}) => {
            const transfer = new DataTransfer()
            transfer.items.add(new File([content], filename, {type:'text/plain'}))
            // Use the ordinary files fallback. Script-created files lack a
            // disk-backed webkit entry, unlike files dragged from Explorer.
            Object.defineProperty(transfer, 'items', {value:[]})
            for (const type of ['dragenter', 'dragover', 'drop']) {
              window.dispatchEvent(new DragEvent(type, {dataTransfer:transfer, cancelable:true}))
            }
          }, {filename:item.path, content:fixtureFile})
        } else {
          const picker = page.locator('input[type=file][accept*=".gcode"][multiple]').first()
          await picker.setInputFiles({
            name:item.path, mimeType:'text/plain', buffer:Buffer.from(fixtureFile),
          }, {timeout:14000})
        }
      } catch {
        const detail = await page.evaluate(() => ({
          excerpt:document.body.innerText.trim().slice(0,200),
          pickers:[...document.querySelectorAll('input[type=file]')].map(input => ({
            accept:input.accept, multiple:input.multiple,
          })),
        }))
        throw new Error('upload widget unavailable: ' + JSON.stringify({...detail,pageErrors}) + ', routes: ' +
          [...observedRoutes].filter(route => !route.includes('/assets/')).join(', '))
      }
      const visible = await page.waitForFunction(filename => document.body.innerText.includes(filename),
        item.path, {timeout:12000}).then(handle => handle.dispose().then(() => true)).catch(() => false)
      assert.equal(uploaded, 1, 'Expected one app upload, routes: ' +
        [...observedRoutes].filter(route => !route.includes('/assets/')).join(', '))
      assert.equal(blockedPrintUpload, 0)
      const thumbnailRendered = await page.locator('img').evaluateAll(images => images.some(image =>
        image.src.includes('/.thumbs/fixture.png') && image.complete && image.naturalWidth > 0))
      await page.goto(origin + (name === 'fluidd' ? '/#/console' : '/console'),
        {waitUntil:'domcontentloaded'})
      const command = page.locator(name === 'fluidd' ?
        '.console-command textarea' : '.gcode-command-field textarea').first()
      await command.fill('TEST_FIXTURE P=7', {timeout:14000})
      await command.press('Enter')
      for (let attempt = 0; attempt < 20 && commandDispatch === 0; attempt++) {
        await page.waitForTimeout(100)
      }
      await page.waitForTimeout(500)
      assert.equal(commandDispatch, 1)
      return {name, appUpload:true, visibleAfterUpload:visible, uploadRequests:uploaded,
        metadataRequests, thumbnailRendered, commandDispatch}
    }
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
    for (const name of ['fluidd', 'mainsail']) {
      try {
        console.log(JSON.stringify(await exercise(browser, name)))
      } catch (error) {
        console.error(name + ': ' + error.message)
        process.exitCode = 1
      }
    }
  } finally {
    await browser.close()
  }
}

main().catch(error => {
  console.error(error.message)
  process.exitCode = 1
})
