'use strict'

const assert = require('node:assert/strict')
const test = require('node:test')
const { sharedSnapshot } = require('./camera-snapshot.cjs')

const jpeg = Buffer.from([255, 216, 1, 255, 217])

test('concurrent clients share one decode and a short cache', async () => {
  let clock = 0
  let decodes = 0
  const snapshot = sharedSnapshot(() => { decodes++; return jpeg }, {now:() => clock})
  const first = snapshot()
  assert.equal(first, snapshot())
  assert.equal(await first, jpeg)
  clock = 999
  assert.equal(await snapshot(), jpeg)
  assert.equal(decodes, 1)
  clock = 1000
  assert.equal(await snapshot(), jpeg)
  assert.equal(decodes, 2)
})

test('an expired or incomplete result cannot hide a new decoding failure', async () => {
  const frames = [jpeg, Buffer.from([255, 216, 255]), jpeg]
  const snapshot = sharedSnapshot(() => frames.shift(), {ttlMillis:0})
  assert.equal(await snapshot(), jpeg)
  await assert.rejects(snapshot(), /complete JPEG/)
  assert.equal(await snapshot(), jpeg)
})
