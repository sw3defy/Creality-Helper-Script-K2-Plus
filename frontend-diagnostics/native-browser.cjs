'use strict'

const fs = require('node:fs/promises')
const path = require('node:path')
const http = require('node:http')
const { pipeline, Readable } = require('node:stream')
const { createRequire } = require('node:module')
const { execFile } = require('node:child_process')
const { promisify } = require('node:util')
const { cameraRead, httpRead, rpcRead } = require('./read-policy.cjs')
const { sharedSnapshot } = require('./camera-snapshot.cjs')
const { cameraBase, cameraQuery } = require('./camera-relay.cjs')

const [, , workspaceArg, nativeArg, browserPath] = process.argv
if (!workspaceArg || !nativeArg || !browserPath) {
  throw new Error('Usage: node native-browser.cjs <asset-and-node-modules-dir> <native-http-origin> <browser-executable>')
}
const workspace = path.resolve(workspaceArg)
const native = new URL(nativeArg)
if (native.protocol !== 'http:' || native.pathname !== '/' ||
    native.username || native.password || native.search || native.hash) {
  throw new Error('Expected the direct native HTTP origin')
}
const requireTools = createRequire(path.join(workspace, 'package.json'))
const { chromium } = requireTools('playwright-core')
const { WebSocket, WebSocketServer } = requireTools('ws')

const contentTypes = {
  '.html':'text/html', '.js':'text/javascript', '.css':'text/css', '.json':'application/json',
  '.webmanifest':'application/manifest+json', '.svg':'image/svg+xml', '.png':'image/png',
  '.woff2':'font/woff2', '.ico':'image/x-icon', '.webp':'image/webp',
}
const order = ['fluidd', 'mainsail']
const localCamera = process.env.K2_LOCAL_CAMERA === '1'
const cameraAuth = process.env.K2_CAMERA_AUTH
if (localCamera && !/^Basic [A-Za-z0-9+/=]+$/.test(cameraAuth ?? '')) {
  throw new Error('Expected the credential supplied by the camera relay supervisor')
}
const extended = process.env.K2_DIAGNOSTIC_EXTENDED === '1'
const recoveringCamera = localCamera && process.env.K2_RECOVERING_CAMERA === '1'
const cameraOverHttp = recoveringCamera && process.env.K2_CAMERA_HTTP_STREAM === '1'
const traceCamera = recoveringCamera && process.env.K2_CAMERA_TRACE === '1'
const exec = promisify(execFile)

async function sampleCamera() {
  const key = process.env.K2_DIAGNOSTIC_SSH_KEY
  if (!key) return null
  if (!/^\d{1,3}(\.\d{1,3}){3}$/.test(native.hostname)) {
    throw new Error('Camera metrics require a direct IPv4 SSH target')
  }
  const { spawn } = require('node:child_process')
  const script = await fs.readFile(path.join(__dirname, 'native-camera-metrics.py'))
  const child = spawn('ssh', [
    '-T', '-i', key, '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
    '-o', 'ConnectTimeout=5', 'root@' + native.hostname, 'python3.9 -B -',
  ], {windowsHide:true, stdio:['pipe','pipe','ignore']})
  const timer = setTimeout(() => child.kill(), 10000)
  let output = ''
  child.stdout.on('data', chunk => { output += chunk })
  child.stdin.on('error', () => {})
  try {
    const code = await new Promise((resolve, reject) => {
      child.once('error', reject)
      child.once('close', resolve)
      child.stdin.end(script)
    })
    return code === 0 ? JSON.parse(output) : null
  } finally {
    clearTimeout(timer)
  }
}

const captureSnapshot = sharedSnapshot(async () => {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 12000)
  try {
    const stream = await fetch(cameraBase + '/api/stream.mp4' + cameraQuery, {
      headers:{authorization:cameraAuth}, signal:controller.signal, redirect:'error',
    })
    if (!stream.ok || !stream.body) throw new Error('The snapshot camera source was unavailable')
    const decode = exec(path.join(workspace, 'ffmpeg.exe'), [
      '-nostdin', '-v', 'error', '-i', 'pipe:0', '-map', '0:v:0',
      '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'mjpeg', 'pipe:1',
    ], {encoding:'buffer', signal:controller.signal, maxBuffer:2 * 1024 * 1024, windowsHide:true})
    pipeline(Readable.fromWeb(stream.body), decode.child.stdin, () => {})
    return (await decode).stdout
  } finally {
    clearTimeout(timer)
    controller.abort()
  }
})

function bridgeCameraUrl(url) {
  return localCamera && url.pathname === '/go2rtc/api/ws' &&
    url.searchParams.get('src') === 'diagnostic_camera' &&
    [...url.searchParams].every(([key, value]) => key === 'src' ||
      key === 'media' && /^(video|video\+audio|video,audio|video audio)$/.test(value))
}

function summary(method, result) {
  if (!result || typeof result !== 'object') return undefined
  if (method === 'server.info') {
    return { api: result.api_version_string, klippy: result.klippy_state,
      failedComponents: result.failed_components?.length, warnings: result.warnings?.length }
  }
  if (['printer.objects.query','printer.objects.subscribe'].includes(method)) {
    const objects = Object.keys(result.status ?? {})
    return { recognizedObjects: objects.length,
      temperature: objects.some(x => ['extruder', 'heater_bed'].includes(x)),
      printStats: objects.includes('print_stats') }
  }
  if (method === 'printer.gcode.help') return { commands: Object.keys(result).length }
  if (method === 'printer.objects.list') {
    const macros = (result.objects ?? []).filter(x => x.toLowerCase().startsWith('gcode_macro '))
    return { macros: macros.length, hidden: macros.filter(x => x.toLowerCase().startsWith('gcode_macro _')).length }
  }
  if (method === 'server.webcams.list') return { webcams: result.webcams?.length }
  if (method === 'server.history.list') return { returned: result.jobs?.length }
  if (method === 'server.files.metadata') return { thumbnails: result.thumbnails?.length ?? 0 }
  if (method === 'access.info') {
    return { loginRequired: result.login_required, trusted: result.trusted, registered: result.registered }
  }
  if (Array.isArray(result)) return { items: result.length }
  return undefined
}

function bridge(name, port, fixtures = false) {
  const rows = new Map()
  let notifications = 0
  const record = (key, status, detail = undefined) => {
    if (!/^[a-zA-Z0-9._:/?-]{1,125}$/.test(key)) key = 'unclassified'
    const label = key + ' ' + status
    const row = rows.get(label) ?? { key, status, count: 0 }
    row.count++
    if (detail !== undefined) row.detail = detail
    rows.set(label, row)
  }
  const assets = path.join(workspace, name)
  const origin = 'http://127.0.0.1:' + port
  const sockets = new WebSocketServer({ noServer: true, maxPayload: 2 * 1024 * 1024 })
  const cameraClients = new Set()
  const cameraTransfers = new Set()
  const server = http.createServer(async (req, res) => {
    if (req.headers.host !== new URL(origin).host || !req.url?.startsWith('/') ||
        req.url.startsWith('//') || req.url.includes('\\')) {
      res.writeHead(400).end()
      return
    }
    const url = new URL(req.url, origin)
    if (cameraOverHttp && req.method === 'GET' &&
        url.pathname === '/stock-first-camera/stream.mp4' && url.search === '') {
      const transfer = http.get(cameraBase + '/api/stream.mp4' + cameraQuery, {
        headers:{authorization:cameraAuth},
      }, response => {
        res.writeHead(response.statusCode, {
          'content-type':response.headers['content-type'] ?? 'application/octet-stream',
          'cache-control':'no-store',
        })
        pipeline(response, res, () => {})
      })
      cameraTransfers.add(transfer)
      transfer.once('close', () => cameraTransfers.delete(transfer))
      transfer.setTimeout(8000, () => transfer.destroy())
      transfer.once('error', () => {
        if (!res.headersSent) res.writeHead(502).end()
        else res.destroy()
      })
      res.once('close', () => transfer.destroy())
      return
    }
    if (recoveringCamera && req.method === 'GET' && url.search === '' &&
        ['/stock-first-camera/', '/stock-first-camera/viewer.mjs'].includes(url.pathname)) {
      res.setHeader('content-security-policy',
        "default-src 'none'; script-src 'self'; connect-src 'self'; media-src blob:; style-src 'unsafe-inline'; frame-ancestors 'self'")
      if (url.pathname.endsWith('.mjs')) {
        res.writeHead(200, {'content-type':'text/javascript'})
        const module = cameraOverHttp ? 'camera-mp4.mjs' : 'camera-viewer.mjs'
        pipeline(require('node:fs').createReadStream(path.join(__dirname, module)), res, () => {})
      } else {
        res.writeHead(200, {'content-type':'text/html; charset=utf-8'}).end(
          '<!doctype html><html data-trace="' + traceCamera +
          '"><meta charset="utf-8"><title>Stock First camera</title>' +
          '<style>body{margin:0;background:#111;color:#fff;text-align:center}video{width:100%;display:block}</style>' +
          '<video autoplay muted playsinline></video><span role="status"></span>' +
          '<script type="module" src="viewer.mjs"></script>')
      }
      return
    }
    const bridgeSnapshot = localCamera && req.method === 'GET' &&
      url.pathname === '/go2rtc/api/frame.jpeg' && url.search === cameraQuery
    if (bridgeSnapshot) {
      try {
        const jpeg = await captureSnapshot()
        record('go2rtc-snapshot', 200)
        res.writeHead(200, {'content-type':'image/jpeg', 'cache-control':'no-store'}).end(jpeg)
      } catch {
        record('go2rtc-snapshot', 502)
        res.writeHead(502).end()
      }
      return
    }
    if (httpRead(req.method, url)) {
      const camera = cameraRead(url)
      const backend = new URL(url.pathname + url.search, native)
      if (camera) backend.port = '4408'
      const transfer = http.request(backend, { method: req.method }, response => {
        record(url.pathname + (camera ? url.search : ''), response.statusCode)
        const headers = {}
        for (const header of ['content-type', 'content-length', 'cache-control', 'www-authenticate']) {
          if (response.headers[header]) headers[header] = response.headers[header]
        }
        res.writeHead(response.statusCode, headers)
        pipeline(response, res, () => {})
      })
      transfer.on('error', () => { if (!res.headersSent) res.writeHead(502).end() })
      res.on('close', () => transfer.destroy())
      transfer.setTimeout(camera ? 12000 : 6000, () => transfer.destroy())
      transfer.end()
      return
    }
    if (req.method !== 'GET' || /^\/(server|printer|machine|access|webcam)/.test(url.pathname)) {
      record(url.pathname, 'local-refusal')
      res.writeHead(403).end()
      return
    }
    try {
      const relative = decodeURIComponent(url.pathname).replace(/^\/+/, '')
      const file = path.resolve(assets, relative || 'index.html')
      if (!file.startsWith(assets + path.sep)) return res.writeHead(403).end()
      const candidate = path.extname(relative) ? file : path.join(assets, 'index.html')
      const data = await fs.readFile(candidate)
      res.writeHead(200, {'content-type': contentTypes[path.extname(candidate)] ?? 'application/octet-stream'}).end(data)
    } catch { res.writeHead(404).end() }
  })
  server.on('upgrade', (req, socket, head) => {
    const socketUrl = new URL(req.url, origin)
    const cameraSocket = bridgeCameraUrl(socketUrl)
    if ((!cameraSocket && req.url !== '/websocket') || req.headers.origin !== origin ||
        req.headers.host !== new URL(origin).host) { socket.destroy(); return }
    sockets.handleUpgrade(req, socket, head, client => {
      if (cameraSocket) {
        cameraClients.add(client)
        client.once('close', () => cameraClients.delete(client))
      }
      const dst = cameraSocket ? new URL('/api/ws' + cameraQuery, cameraBase) :
        new URL('/websocket', native)
      dst.protocol = 'ws:'
      const upstream = new WebSocket(dst, {handshakeTimeout:5000, maxPayload:2 * 1024 * 1024,
        headers:cameraSocket ? {authorization:cameraAuth} : undefined})
      const pending = new Map()
      const queued = []
      const close = () => { upstream.terminate(); client.terminate() }
      upstream.on('open', () => {
        record(cameraSocket ? 'go2rtc-media' : 'websocket', 'native-open')
        for (const data of queued.splice(0)) upstream.send(data)
      })
      upstream.on('message', data => {
        let payload
        try { payload = JSON.parse(data) } catch { return }
        if (cameraSocket) {
          if (client.readyState === WebSocket.OPEN &&
              ['webrtc/answer', 'webrtc/candidate', 'error'].includes(payload.type)) {
            record('go2rtc-media', payload.type.replace('/', '-'))
            client.send(data.toString())
          }
          return
        }
        if (payload.method === 'notify_status_update') notifications++
        if (pending.has(payload.id)) {
          const { method, directoryRoot } = pending.get(payload.id)
          pending.delete(payload.id)
          record(directoryRoot ? method + '/' + directoryRoot : method,
            payload.error ? ('rpc-' + payload.error.code) : 'native-result',
            summary(method, payload.result))
          if (fixtures && method === 'server.webcams.list' &&
              Array.isArray(payload.result?.webcams) && payload.result.webcams.length === 0) {
            payload.result = { webcams: [{
              uid: '0104beef-0000-4000-8000-000000000001', name: 'TEST 01.04 camera fixture',
              enabled:true, service:recoveringCamera ? 'iframe' :
                localCamera ? 'webrtc-go2rtc' : 'mjpegstreamer',
              target_fps:8, target_fps_idle:5,
              stream_url:recoveringCamera ? origin + '/stock-first-camera/' :
                localCamera ? origin + '/go2rtc/' + cameraQuery : '/webcam/?action=stream',
              snapshot_url:localCamera ? origin + '/go2rtc/api/frame.jpeg' + cameraQuery :
                '/webcam/?action=snapshot',
              flip_horizontal:false, flip_vertical:false, rotation:0, aspect_ratio:'16:9',
              icon:'mdiWebcam', location:'printer', source:'database',
            }] }
            data = Buffer.from(JSON.stringify(payload))
            record(method, 'fixture-record')
          }
        }
        if (client.readyState === WebSocket.OPEN) client.send(data.toString())
      })
      client.on('message', data => {
        let payload
        try { payload = JSON.parse(data) } catch { return }
        if (cameraSocket) {
          if (!['webrtc/offer', 'webrtc/candidate'].includes(payload?.type) ||
              typeof payload.value !== 'string' || payload.value.length > 12000) return close()
          if (upstream.readyState === WebSocket.OPEN) upstream.send(data.toString())
          else if (upstream.readyState === WebSocket.CONNECTING && queued.length < 24) queued.push(data.toString())
          else close()
          return
        }
        if (!rpcRead(payload)) {
          record(typeof payload?.method === 'string' ? payload.method : 'unclassified-rpc', 'local-refusal')
          if (typeof payload?.id === 'number' || typeof payload?.id === 'string') {
            client.send(JSON.stringify({jsonrpc:'2.0', id:payload.id,
              error:{code:403,message:'Read-only test refused this request'}}))
          }
          return
        }
        if (pending.has(payload.id) || pending.size >= 128) return close()
        const directory = payload.method === 'server.files.get_directory' &&
          typeof payload.params?.path === 'string' ? payload.params.path.split('/')[0] : undefined
        const directoryRoot = directory === undefined ? undefined :
          ['gcodes', 'config', 'config_examples', 'docs', 'logs', 'timelapse'].includes(directory) ?
            directory : 'other'
        pending.set(payload.id, {method:payload.method, directoryRoot})
        if (upstream.readyState === WebSocket.OPEN) upstream.send(data.toString())
        else if (upstream.readyState === WebSocket.CONNECTING) queued.push(data.toString())
        else close()
      })
      client.on('error', close)
      client.on('close', close)
      upstream.on('unexpected-response', (_request, response) => {
        record('websocket', response.statusCode)
        response.resume()
        close()
      })
      upstream.on('error', error => {
        record('websocket', 'native-error', {
          code: error.code ?? null,
          closedBeforeOpen: /closed before the connection was established/i.test(error.message),
          timeout: /timed out/i.test(error.message),
        })
        close()
      })
      upstream.on('close', close)
    })
  })
  return { origin, start: () => new Promise((resolve, reject) => {
    server.once('error', reject).listen(port, '127.0.0.1', resolve)
  }), stop: () => {
    for (const client of sockets.clients) client.terminate()
    sockets.close()
    server.closeAllConnections()
    server.close()
  }, interruptCamera:() => {
    const count = cameraClients.size + cameraTransfers.size
    for (const client of cameraClients) client.terminate()
    for (const transfer of cameraTransfers) transfer.destroy()
    return count
  }, evidence: () => ({ statusNotifications: notifications, routes: [...rows.values()] }) }
}

async function main() {
  const fixtures = process.env.K2_CAMERA_FIXTURE === '1'
  const gateways = order.map((name, i) => bridge(name, 14104 + i, fixtures))
  const allowedOrigins = new Set(gateways.map(gateway => gateway.origin))
  const baseline = localCamera ? await sampleCamera() : null
  let liveSample
  const healthController = new AbortController()
  let healthMonitor
  let nativeHealth = 0
  const healthErrors = []
  const activeCameras = new Set()
  const nativeSamples = []
  let simulatedNetworkLoss
  async function checkNativeHealth() {
    try {
      const status = await fetch(new URL('/server/info', native), {
        redirect:'error', signal:AbortSignal.any([healthController.signal, AbortSignal.timeout(3000)]),
      })
      if (!status.ok || (await status.json()).result?.klippy_state !== 'ready') {
        healthErrors.push('native Klippy readiness check failed')
        await browser?.close()
        return false
      }
      nativeHealth++
      return true
    } catch {
      if (!healthController.signal.aborted) {
        healthErrors.push('native Moonraker health request failed')
        await browser?.close()
      }
      return false
    }
  }
  async function diagnosticContext(browser) {
    const context = await browser.newContext({viewport:{width:1365,height:900}, serviceWorkers:'block'})
    await context.route('**/*', route => {
      if (allowedOrigins.has(new URL(route.request().url()).origin)) return route.continue()
      return route.abort()
    })
    // Let the owned camera socket use Chromium's real transport. The
    // Playwright WebSocket forwarding layer can mask peer-close semantics.
    await context.routeWebSocket(url => !(
      recoveringCamera && allowedOrigins.has('http://' + url.host) && bridgeCameraUrl(url)
    ), route => {
      const url = new URL(route.url())
      if (allowedOrigins.has('http://' + url.host) &&
          (url.pathname === '/websocket' || bridgeCameraUrl(url))) route.connectToServer()
      else route.close()
    })
    return context
  }
  const waitForVideo = page => page.waitForFunction(() => {
    const frame = document.querySelector('iframe[src$="/stock-first-camera/"]')?.contentDocument
    return [...(frame ?? document).querySelectorAll('video')]
      .some(video => video.videoWidth > 0 && video.getVideoPlaybackQuality().totalVideoFrames > 0)
  },
    undefined, {timeout:18000}).catch(() => null)
  let browser
  try {
    for (const gateway of gateways) await gateway.start()
    if (extended && !await checkNativeHealth()) throw new Error(healthErrors[0])
    browser = await chromium.launch({ executablePath: browserPath, headless: true })
    if (extended) healthMonitor = setInterval(checkNativeHealth, 5000)
    const context = await diagnosticContext(browser)
    if (traceCamera) {
      const pages = await Promise.all(gateways.map(async gateway => {
        const page = await context.newPage()
        await page.goto(gateway.origin, {waitUntil:'domcontentloaded', timeout:20000})
        const ready = await waitForVideo(page)
        if (!ready) throw new Error('Both clients must have live video before fault injection')
        await ready.dispose()
        return page
      }))
      const series = []
      async function sample(phase, count) {
        for (let index = 0; index < count; index++) {
          const response = await fetch(cameraBase + '/api/streams' + cameraQuery, {
            headers:{authorization:cameraAuth}, redirect:'error', signal:AbortSignal.timeout(2000),
          })
          if (!response.ok) throw new Error('Camera relay telemetry failed')
          const stream = await response.json()
          series.push({phase, index, sources:(stream.producers ?? []).map(source => ({
            format: source.format_name === 'webrtc' ? 'webrtc' : 'other',
            bytes: Number.isSafeInteger(source.bytes_recv) ? source.bytes_recv : null,
            packets: (source.receivers ?? []).map(track => track.packets ?? null),
          })), consumers:stream.consumers?.length,
          viewers:await Promise.all(pages.map(page => page.evaluate(() => {
            const frame = document.querySelector('iframe[src$="/stock-first-camera/"]')
            return frame?.contentWindow?.cameraMediaStats ?? null
          })))})
          await new Promise(resolve => setTimeout(resolve, 1250))
        }
      }
      await sample('both-live', 3)
      const closed = gateways[0].interruptCamera()
      await sample('fluidd-signaling-drop', 4)
      const reconnect = page => page.evaluate(() => {
        const frame = document.querySelector('iframe[src$="/stock-first-camera/"]')
        // Schedule the fault so document replacement cannot interrupt evaluation.
        frame?.contentWindow?.setTimeout(() => frame.contentWindow.disconnectCameraForTrace?.(), 0)
      })
      await reconnect(pages[0])
      await sample('fluidd-peer-replacement', 10)
      const bothClosed = gateways.map(gateway => gateway.interruptCamera())
      await Promise.all(pages.map(reconnect))
      await sample('both-peer-replacement', 12)
      await context.setOffline(true)
      await Promise.all(pages.map(reconnect))
      await sample('browser-offline', 3)
      await context.setOffline(false)
      await sample('browser-network-restored', 12)
      console.log(JSON.stringify({closed, bothClosed, nativeHealth, healthErrors,
        before:baseline, after:await sampleCamera(), series}, null, 2))
      return
    }
    const screens = await Promise.all(gateways.map(async gateway => {
      const page = await context.newPage()
      let errors = 0
      page.on('pageerror', () => errors++)
      const started = Date.now()
      await page.goto(gateway.origin, {waitUntil:'domcontentloaded', timeout:20000})
      const firstFrame = localCamera && extended ? await waitForVideo(page) : null
      const startupMillis = firstFrame ? Date.now() - started : null
      await firstFrame?.dispose()
      await page.waitForTimeout(localCamera ? (extended ? 1500 : 15000) : 7000)
      const inspect = async () => page.evaluate(() => {
        const text = document.body.innerText
        const frame = document.querySelector('iframe[src$="/stock-first-camera/"]')?.contentDocument
        return {
          mounted: document.body.innerText.trim().length > 20,
          temperatures: /extruder|temperature|heater bed/i.test(text),
          macros: /macros/i.test(text),
          disconnected: /reconnecting|connecting to moonraker|moonraker.*disconnected/i.test(text),
          state: /\b(?:standby|ready|idle)\b/i.test(text),
          cameraCard: /TEST 01\.04 camera fixture/i.test(text),
          cameraViewer: frame?.querySelector('[role=status]')?.textContent,
          cameraRendered: [...document.images].some(image =>
            image.src.includes('/webcam') && image.complete && image.naturalWidth > 0),
          decodedVideo: [...(frame ?? document).querySelectorAll('video')].map(video => ({
            frames: video.getVideoPlaybackQuality().totalVideoFrames,
            width: video.videoWidth, height: video.videoHeight,
          })).filter(video => video.frames > 0),
        }
      })
      const initial = await inspect()
      let advanced = false
      let snapshot = null
      let interrupted = null
      let networkRestored = null
      let decodedStill = null
      const sustained = []
      if (localCamera) {
        await page.waitForTimeout(2500)
        const next = await inspect()
        advanced = Boolean(initial.decodedVideo[0] &&
          next.decodedVideo[0]?.frames > initial.decodedVideo[0].frames)
        liveSample ??= (async () => {
          const response = await fetch(cameraBase + '/api/streams' + cameraQuery, {
            signal:AbortSignal.timeout(2500), redirect:'error', headers:{authorization:cameraAuth},
          })
          const stream = response.ok ? await response.json() : {}
          const streams = {producers:stream.producers?.length, consumers:stream.consumers?.length}
          return {...streams, nativeProcesses:await sampleCamera()}
        })()
        await liveSample
        if (extended) {
          if (advanced) activeCameras.add(gateway.origin)
          if (activeCameras.size === 2) console.error('Both browser camera feeds are live for the sustained viewing check.')
          let previous = (await inspect()).decodedVideo[0]?.frames ?? 0
          const windows = recoveringCamera && process.env.K2_OWNER_PREVIEW !== '1' ? 2 : 6
          for (let interval = 0; interval < windows; interval++) {
            await page.waitForTimeout(10000)
            const current = (await inspect()).decodedVideo[0]?.frames ?? 0
            sustained.push(current - previous)
            previous = current
            if (gateway === gateways[0] && (interval === 1 || interval === 3)) {
              nativeSamples.push(await sampleCamera())
            }
          }
        }
        snapshot = await page.evaluate(async () => {
          const started = performance.now()
          const response = await fetch('/go2rtc/api/frame.jpeg?src=diagnostic_camera')
          if (!response.ok) return {status: response.status}
          const image = await createImageBitmap(await response.blob())
          const dimensions = {status:response.status, width:image.width, height:image.height,
            millis:Math.round(performance.now() - started)}
          image.close()
          return dimensions
        }).catch(() => ({status:'browser-error'}))
        if (extended) {
          decodedStill = await page.evaluate(() => {
            const frame = document.querySelector('iframe[src$="/stock-first-camera/"]')?.contentDocument
            const video = [...(frame ?? document).querySelectorAll('video')].find(item => item.videoWidth > 0)
            if (!video) return null
            const canvas = document.createElement('canvas')
            canvas.width = video.videoWidth
            canvas.height = video.videoHeight
            canvas.getContext('2d').drawImage(video, 0, 0)
            return { width:canvas.width, height:canvas.height,
              jpeg:canvas.toDataURL('image/jpeg').startsWith('data:image/jpeg;base64,') }
          }).catch(() => null)
          if (process.env.K2_OWNER_PREVIEW !== '1') {
            const closed = gateway.interruptCamera()
            await page.waitForTimeout(10000)
            const before = (await inspect()).decodedVideo[0]?.frames ?? 0
            await page.waitForTimeout(2000)
            const after = await inspect()
            interrupted = {closed, resumed:(after.decodedVideo[0]?.frames ?? 0) > before,
              viewer:after.cameraViewer}
          }
          if (recoveringCamera && process.env.K2_OWNER_PREVIEW !== '1') {
            simulatedNetworkLoss ??= (async () => {
              await context.setOffline(true)
              for (const gateway of gateways) gateway.interruptCamera()
              await new Promise(resolve => setTimeout(resolve, 3000))
              await context.setOffline(false)
            })()
            await simulatedNetworkLoss
            const restored = await waitForVideo(page)
            networkRestored = Boolean(restored)
            await restored?.dispose()
          }
        }
      }
      const nav = await page.locator('a[href]').evaluateAll(anchors => [...new Set(
        anchors.map(el => el.getAttribute('href')).filter(href => /^(?:\/|#\/)(?:jobs|files|gcodes|history|settings)(?:[/?#]|$)/.test(href))
      )])
      const pages = []
      for (const href of nav) {
        await page.goto(new URL(href, gateway.origin).href, { waitUntil: 'domcontentloaded' })
        await page.waitForTimeout(4000)
        pages.push({ route: href, ...await inspect() })
      }
      await page.goto(gateway.origin, {waitUntil:'domcontentloaded'})
      await page.reload({waitUntil:'domcontentloaded'})
      await page.waitForTimeout(localCamera ? 12000 : 4500)
      return { initial, advanced, startupMillis, sustained, snapshot, decodedStill, interrupted,
        networkRestored, pages,
        refreshed: await inspect(), pageErrors: errors }
    }))
    const evidence = order.map((name, i) => ({ name, ...screens[i], ...gateways[i].evidence() }))
    let browserRestart
    if (localCamera && extended && healthErrors.length === 0) {
      await browser.close()
      browser = await chromium.launch({executablePath:browserPath, headless:true})
      const restarted = await diagnosticContext(browser)
      browserRestart = await Promise.all(gateways.map(async (gateway, index) => {
        const page = await restarted.newPage()
        await page.goto(gateway.origin, {waitUntil:'domcontentloaded', timeout:20000})
        const video = await waitForVideo(page)
        await video?.dispose()
        return {name:order[index], videoDecoded:Boolean(video)}
      }))
    }
    console.log(JSON.stringify({ webcamFixture:fixtures, baseline, nativeHealth, healthErrors,
      simultaneousCamera:await liveSample, nativeSamples, evidence, browserRestart }, null, 2))
  } finally {
    clearInterval(healthMonitor)
    healthController.abort()
    if (browser) await browser.close()
    for (const gateway of gateways) gateway.stop()
  }
}

main().catch(error => {
  console.error(error.name + ': ' + error.message.split('\n')[0])
  process.exitCode = 1
})
