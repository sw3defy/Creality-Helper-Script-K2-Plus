import assert from 'node:assert/strict'
import test from 'node:test'
import { cameraSession } from './camera-viewer.mjs'

function fixture(reloadPlayer) {
  const sockets = []
  const peers = []
  const video = {srcObject:null, videoWidth:0, frames:0,
    getVideoPlaybackQuality:() => ({totalVideoFrames:video.frames})}
  const status = {}
  let step
  let clock = 0
  class Socket extends EventTarget {
    readyState = 1
    close() {
      this.readyState = 3
      this.dispatchEvent(new Event('close'))
    }
  }
  const {stop} = cameraSession({
    video, status, url:'ws://fixture.invalid', createStream:track => track,
    makePeer:() => {
      const peer = new EventTarget()
      peer.close = () => { peer.closed = true }
      peers.push(peer)
      return peer
    },
    makeSocket:() => {
      const socket = new Socket()
      sockets.push(socket)
      return socket
    },
    every:handler => { step = handler; return 42 },
    cancel:id => assert.equal(id, 42),
    now:() => clock,
    reloadPlayer,
  })
  return {sockets, peers, status, video, stop, advance:time => { clock = time; step() }}
}

test('a dead signaling socket creates one fresh peer and ignores obsolete events', () => {
  const {sockets, peers, status, stop, advance} = fixture()
  sockets[0].close()
  assert.equal(peers[0].closed, true)
  assert.equal(status.textContent, 'Reconnecting camera')
  advance(499)
  assert.equal(sockets.length, 1)
  advance(500)
  sockets[0].dispatchEvent(new Event('error'))
  assert.equal(sockets.length, 2)
  assert.equal(peers[1].closed, undefined)
  stop()
  advance(60000)
  assert.equal(sockets.length, 2)
  assert.equal(peers[1].closed, true)
})

test('a stalled decoder is replaced even if the signaling socket stays open', () => {
  const {sockets, peers, stop, advance} = fixture()
  advance(9999)
  assert.equal(sockets[0].readyState, 1)
  advance(10000)
  assert.equal(peers[0].closed, true)
  advance(10500)
  assert.equal(sockets.length, 2)
  stop()
})

test('a signaling close leaves a healthy media peer connected', () => {
  const {sockets, peers, video, status, stop, advance} = fixture()
  video.videoWidth = 1920
  video.frames = 1
  peers[0].connectionState = 'connected'
  advance(500)
  sockets[0].close()
  video.frames = 15
  advance(1500)
  assert.equal(peers[0].closed, undefined)
  assert.equal(sockets.length, 1)
  assert.equal(status.textContent, 'Live')
  stop()
})

test('a stalled established peer requests a fresh player document once', () => {
  let reloads = 0
  const {sockets, peers, video, stop, advance} = fixture(() => { reloads++ })
  video.videoWidth = 1920
  video.frames = 1
  advance(500)
  advance(10500)
  assert.equal(peers[0].closed, true)
  assert.equal(reloads, 1)
  sockets[0].dispatchEvent(new Event('error'))
  assert.equal(reloads, 1)
  stop()
})
