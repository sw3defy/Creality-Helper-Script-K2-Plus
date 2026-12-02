'use strict'
const test = require('node:test')
const assert = require('node:assert/strict')
const { httpRead, rpcRead } = require('./read-policy.cjs')

test('only approved direct API and camera reads pass', () => {
  const read = path => httpRead('GET', new URL(path, 'http://localhost'))
  assert.ok(read('/printer/objects/query?extruder'))
  assert.ok(read('/webcam/?action=stream'))
  assert.ok(read('/webcam2/?action=snapshot'))
  assert.equal(read('/webcam/?action=other'), false)
  assert.equal(read('/machine/update/status?refresh=true'), false)
  assert.equal(read('/server/database/item?namespace=secrets'), false)
  assert.equal(read('/printer/gcode/script?script=G28'), false)
  assert.equal(httpRead('POST', new URL('http://localhost/server/files/list')), false)
  for (const [method, path] of [
    ['POST', '/server/files/upload'], ['DELETE', '/server/files/gcodes/test.gcode'],
    ['POST', '/printer/print/start'], ['POST', '/server/database/item'],
  ]) {
    assert.equal(httpRead(method, new URL(path, 'http://localhost')), false)
  }
})

test('JSON-RPC reads exclude commands, batches and dangerous read parameters', () => {
  const rpc = (method, params) => ({jsonrpc:'2.0', id: 1, method, params})
  assert.ok(rpcRead(rpc('printer.objects.subscribe', {objects:{extruder:null}})))
  assert.ok(rpcRead(rpc('server.database.get_item', {namespace:'fluidd'})))
  for (const method of ['printer.gcode.script', 'printer.print.start', 'server.database.post_item',
    'machine.services.restart', 'server.webcams.post_item']) {
    assert.equal(rpcRead(rpc(method)), false)
  }
  assert.equal(rpcRead(rpc('server.database.get_item', {namespace:'moonraker'})), false)
  assert.equal(rpcRead(rpc('machine.update.status', {refresh:true})), false)
  assert.equal(rpcRead(rpc('server.connection.identify', {api_key:'fixture'})), false)
  assert.equal(rpcRead([rpc('printer.info')]), false)
})
