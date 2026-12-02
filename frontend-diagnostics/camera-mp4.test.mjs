import assert from 'node:assert/strict'
import test from 'node:test'
import { setTimeout as delay } from 'node:timers/promises'
import { watchMp4 } from './camera-mp4.mjs'

test('a failed media transfer retries and teardown aborts the new request', async () => {
  const status = {}
  const video = {videoWidth:0, getVideoPlaybackQuality:() => ({totalVideoFrames:0})}
  const attempts = []
  let restarted
  const retry = new Promise(resolve => { restarted = resolve })
  const stop = watchMp4(video, status, async (_video, signal) => {
    attempts.push(signal)
    if (attempts.length === 1) throw new Error('simulated network loss')
    restarted()
    await new Promise(resolve => signal.addEventListener('abort', resolve, {once:true}))
  })
  try {
    await Promise.race([retry, delay(2500, undefined, {ref:false}).then(() => {
      throw new Error('Viewer did not retry the transfer')
    })])
    assert.equal(attempts.length, 2)
    assert.equal(status.textContent, 'Reconnecting camera')
  } finally {
    stop()
  }
  assert.equal(attempts[1].aborted, true)
})
