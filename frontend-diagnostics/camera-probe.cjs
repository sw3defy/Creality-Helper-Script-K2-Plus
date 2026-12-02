'use strict'

// Start one disposable workstation viewer for the previously verified native
// Creality WebRTC camera source. No proxy or process is installed on the printer.
const { spawn } = require('node:child_process')
const path = require('node:path')
const { cameraBase, cameraQuery, startCameraRelay } = require('./camera-relay.cjs')

const [, , workspaceArg, nativeArg, ...command] = process.argv
if (!workspaceArg || !nativeArg) throw new Error('Expected the diagnostic workspace and native origin')
const workspace = path.resolve(workspaceArg)

async function media(endpoint, maxBytes, authorization) {
  let response
  let bytes = 0
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 9000)
  try {
    response = await fetch(cameraBase + endpoint + cameraQuery, {
      signal:controller.signal, redirect:'error', headers:{authorization},
    })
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
  const relay = await startCameraRelay(workspace, nativeArg)
  try {
    const extended = process.env.K2_DIAGNOSTIC_EXTENDED === '1' && command.length > 0
    const mp4 = extended ? null : await media('/api/stream.mp4', 192 * 1024, relay.authorization)
    const snapshot = extended ? null : await media('/api/frame.jpeg', 512 * 1024, relay.authorization)
    console.log(JSON.stringify({ oneWorkstationBridge:true, mp4, snapshot }))
    if (command.length && (extended || (mp4.status === 200 && mp4.bytes > 1024))) {
      const browserRun = spawn(process.execPath, command, {
        windowsHide:true, stdio:'inherit',
        env: {...process.env,K2_CAMERA_FIXTURE:'1',K2_LOCAL_CAMERA:'1',K2_CAMERA_AUTH:relay.authorization},
      })
      const result = await new Promise((resolve, reject) => {
        browserRun.once('error', reject)
        browserRun.once('close', resolve)
      })
      if (result !== 0) throw new Error('Browser camera diagnostic failed')
    }
  } finally {
    await relay.stop()
  }
}

main().catch(error => {
  console.error(error.name + ': ' + error.message.split('\n')[0])
  process.exitCode = 1
})
