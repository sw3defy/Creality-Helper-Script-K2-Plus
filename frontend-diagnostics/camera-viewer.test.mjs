import assert from 'node:assert/strict'
import test from 'node:test'
import { cameraSession } from './camera-viewer.mjs'

function fixture() {
  const sockets = []
  const peers = []
  const video = {srcObject:null, videoWidth:0, getVideoPlaybackQuality:() => ({totalVideoFrames:0})}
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
  const stop = cameraSession({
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
  })
  return {sockets, peers, status, stop, advance:time => { clock = time; step() }}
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
