'use strict'

const { spawn } = require('node:child_process')
const { createHash, randomBytes } = require('node:crypto')
const { createReadStream } = require('node:fs')
const fs = require('node:fs/promises')
const path = require('node:path')
const { setTimeout: delay } = require('node:timers/promises')

const cameraBase = 'http://127.0.0.1:19840'
const cameraQuery = '?src=diagnostic_camera'
const go2rtcDigest = '923d57252e8139a69c52e4acc1e399a640244a8ef457fd9b7267a25847d68f8c'
const ffmpegDigest = '1326dde4c84ff1f96fe6b8916c5bed29e163e9b5dccf995f6f3db069d143ec5e'

async function verifyBinary(file, expected) {
  const info = await fs.lstat(file)
  if (!info.isFile() || info.nlink !== 1) throw new Error('Expected an independent regular camera binary')
  const digest = createHash('sha256')
  for await (const chunk of createReadStream(file)) digest.update(chunk)
  if (digest.digest('hex') !== expected) throw new Error('Camera binary digest mismatch')
}

function nativeSource(origin) {
  const uri = new URL(origin)
  if (!/^\d{1,3}(\.\d{1,3}){3}$/.test(uri.hostname) ||
      uri.protocol !== 'http:' || uri.username || uri.password ||
      uri.pathname !== '/' || uri.search || uri.hash) {
    throw new Error('Expected a direct IPv4 HTTP origin')
  }
  uri.pathname = '/call/webrtc_local'
  uri.port = '8000'
  uri.hash = 'format=creality'
  return 'webrtc:' + uri.href
}

async function startCameraRelay(workspace, origin) {
  const source = nativeSource(origin)
  const binary = path.join(workspace, 'camera', 'go2rtc.exe')
  await Promise.all([
    verifyBinary(binary, go2rtcDigest),
    verifyBinary(path.join(workspace, 'ffmpeg.exe'), ffmpegDigest),
  ])
  const directory = await fs.mkdtemp(path.join(workspace, 'camera-run-'))
  const config = path.join(directory, 'go2rtc.yaml')
  const password = randomBytes(24).toString('hex')
  const authorization = 'Basic ' + Buffer.from('camera:' + password).toString('base64')
  let child
  let completed
  let stopped
  function stop() {
    stopped ??= (async () => {
      if (child?.exitCode === null && child.signalCode === null) child.kill()
      await completed
      await fs.unlink(config).catch(error => {
        if (error.code !== 'ENOENT') throw error
      })
      await fs.rmdir(directory)
    })()
    return stopped
  }
  try {
    await fs.writeFile(config, [
      'api:', '  listen: "127.0.0.1:19840"', '  local_auth: true',
      '  username: camera', '  password: "' + password + '"',
      '  allow_paths: ["/api/streams", "/api/ws", "/api/stream.mp4", "/api/frame.jpeg"]',
      'rtsp:', '  listen: ""',
      'webrtc:', '  listen: "127.0.0.1:18555"', '  candidates:', '    - "127.0.0.1:18555"',
      'streams:', '  diagnostic_camera: ' + JSON.stringify(source),
      '',
    ].join('\n'), {flag:'wx', mode:0o600})
    child = spawn(binary, ['-c', config], {
      cwd:directory, windowsHide:true, stdio:['ignore','pipe','pipe'],
    })
    let tail = ''
    let apiReady = false
    let mediaTCP = false
    let mediaUDP = false
    child.stdout.on('data', data => {
      const output = tail + data.toString()
      apiReady ||= output.includes('[api] listen addr=127.0.0.1:19840')
      mediaTCP ||= output.includes('[webrtc] listen tcp addr=127.0.0.1:18555')
      mediaUDP ||= output.includes('[webrtc] listen udp addr=127.0.0.1:18555')
      tail = output.slice(-150)
    })
    child.stderr.resume()
    let finished = false
    completed = new Promise(resolve => {
      child.once('error', () => { finished = true })
      child.once('close', () => { finished = true; resolve() })
    })
    for (let attempt = 0; attempt < 20 && !finished; attempt++) {
      if (apiReady && mediaTCP && mediaUDP) {
        const reply = await fetch(cameraBase + '/api/streams' + cameraQuery, {
          signal:AbortSignal.timeout(250), redirect:'error', headers:{authorization},
        }).catch(() => null)
        if (reply?.ok && !finished) {
          await reply.body.cancel()
          return {stop, completed, authorization}
        }
      }
      await delay(150)
    }
    throw new Error('The owned go2rtc listeners did not become ready')
  } catch (error) {
    await stop()
    throw error
  }
}

module.exports = { cameraBase, cameraQuery, nativeSource, startCameraRelay, verifyBinary }
