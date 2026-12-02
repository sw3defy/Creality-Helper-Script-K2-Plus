'use strict'

// Start one disposable workstation viewer for the previously verified native
// Creality WebRTC camera source. No proxy or process is installed on the printer.
const { spawn } = require('node:child_process')
const fs = require('node:fs/promises')
const path = require('node:path')

const [, , workspaceArg, nativeArg, ...command] = process.argv
if (!workspaceArg || !nativeArg) throw new Error('Expected the diagnostic workspace and native origin')
const native = new URL(nativeArg)
if (!/^\d{1,3}(\.\d{1,3}){3}$/.test(native.hostname) ||
    native.protocol !== 'http:' || native.username || native.password ||
    native.pathname !== '/' || native.search || native.hash) {
  throw new Error('Expected a direct IPv4 HTTP origin')
}
const workspace = path.resolve(workspaceArg)
const local = 'http://127.0.0.1:19840'
const uri = new URL('/call/webrtc_local', native)
uri.port = '8000'
uri.hash = 'format=creality'

async function media(endpoint, maxBytes) {
  let response
  let bytes = 0
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 9000)
  try {
    response = await fetch(local + endpoint + '?src=diagnostic_camera', {signal:controller.signal})
    for await (const chunk of response.body) {
      bytes += chunk.length
      if (bytes >= maxBytes) break
    }
  } catch {
    // Streaming endpoints intentionally have a time and size budget.
  } finally {
    clearTimeout(timer)
    controller.abort()
  }
  return { status:response?.status ?? null, type:response?.headers.get('content-type'), bytes }
}

async function main() {
  const config = path.join(workspace, 'camera-diagnostic.yaml')
  await fs.writeFile(config, [
    'api:', '  listen: "127.0.0.1:19840"',
    'rtsp:', '  listen: ""',
    'webrtc:', '  listen: "127.0.0.1:18555"', '  candidates:', '    - "127.0.0.1:18555"',
    'streams:', '  diagnostic_camera: ' + JSON.stringify('webrtc:' + uri.href),
    '',
  ].join('\n'), {mode:0o600})
  const child = spawn(path.join(workspace, 'camera', 'go2rtc.exe'), ['-c', config], {
    cwd:workspace, windowsHide:true, stdio:['ignore','pipe','pipe'],
  })
  let starts = 0
  child.stdout.on('data', data => {
    if (data.toString().includes('listen addr=127.0.0.1:19840')) starts++
  })
  child.stderr.resume()
  const completed = new Promise((resolve, reject) => {
    child.once('error', reject)
    child.once('close', resolve)
  })
  try {
    let active = false
    for (let attempt = 0; attempt < 20 && child.exitCode === null; attempt++) {
      try {
        const check = await fetch(local + '/api/streams?src=diagnostic_camera', {
          signal:AbortSignal.timeout(250),
        })
        if (check.ok && starts) { active = true; break }
      } catch {}
      await new Promise(resolve => setTimeout(resolve, 150))
    }
    if (!active) throw new Error('The local go2rtc API did not become ready')
    const mp4 = await media('/api/stream.mp4', 192 * 1024)
    const snapshot = await media('/api/frame.jpeg', 512 * 1024)
    console.log(JSON.stringify({ oneWorkstationBridge:true, mp4, snapshot }))
    if (command.length && mp4.status === 200 && mp4.bytes > 1024) {
      const browserRun = spawn(process.execPath, command, {
        windowsHide:true, stdio:'inherit',
        env: {...process.env,K2_CAMERA_FIXTURE:'1',K2_LOCAL_CAMERA:'1'},
      })
      const result = await new Promise((resolve, reject) => {
        browserRun.once('error', reject)
        browserRun.once('close', resolve)
      })
      if (result !== 0) throw new Error('Browser camera diagnostic failed')
    }
  } finally {
    if (child.exitCode === null) child.kill()
    await completed
  }
}

main().catch(error => {
  console.error(error.name + ': ' + error.message.split('\n')[0])
  process.exitCode = 1
})
