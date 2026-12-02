'use strict'

const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const test = require('node:test')
const { nativeSource, verifyBinary } = require('./camera-relay.cjs')

test('only a plain native IPv4 origin can select the fixed source', () => {
  assert.equal(nativeSource('http://192.0.2.1:7125'),
    'webrtc:http://192.0.2.1:8000/call/webrtc_local#format=creality')
  for (const origin of ['http://name.local', 'http://user@192.0.2.1',
    'http://192.0.2.1/other', 'http://192.0.2.1/?other=1', 'https://192.0.2.1']) {
    assert.throws(() => nativeSource(origin), /direct IPv4/)
  }
})

test('the executable verifier refuses an unexpected digest or linked file', async () => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'k2-relay-test-'))
  const original = path.join(directory, 'original')
  const linked = path.join(directory, 'linked')
  const digest = '2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881'
  try {
    await fs.writeFile(original, 'x')
    await verifyBinary(original, digest)
    await assert.rejects(verifyBinary(original, '0'.repeat(64)), /digest mismatch/)
    await fs.link(original, linked)
    await assert.rejects(verifyBinary(original, digest), /regular camera binary/)
  } finally {
    await fs.unlink(linked).catch(() => {})
    await fs.unlink(original)
    await fs.rmdir(directory)
  }
})
