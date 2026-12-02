'use strict'

// Workstation-only diagnostics. Every native operation is picked explicitly.
const paths = new Set([
  '/server/info', '/server/config', '/server/temperature_store', '/server/gcode_store',
  '/server/files/list', '/server/files/roots', '/server/files/metadata', '/server/files/directory',
  '/server/history/list', '/server/history/totals', '/server/webcams/list',
  '/server/database/list', '/server/database/item', '/server/job_queue/status',
  '/printer/info', '/printer/objects/list', '/printer/objects/query', '/printer/gcode/help',
  '/machine/system_info', '/machine/proc_stats', '/machine/update/status',
  '/access/info', '/access/user', '/access/users/list',
])
const methods = new Set([
  ...[...paths].map(path => path.slice(1).replaceAll('/', '.')),
  'server.connection.identify', 'server.database.get_item', 'server.files.get_directory',
  'printer.objects.subscribe', 'server.announcements.list', 'server.version',
  'server.webcams.get_item', 'server.files.thumbnails', 'printer.endstop.query',
  'access.get_user', 'server.history.get_job', 'server.timelapse.get_settings',
  'machine.device_power.devices', 'server.spoolman.status', 'machine.peripherals.serial',
  'machine.peripherals.usb', 'server.sensors.list',
])
const namespaces = new Set(['fluidd', 'mainsail', 'webcams', 'gcode_metadata'])

function cameraRead(url) {
  return /^\/webcam[234]?\/$/.test(url.pathname) &&
    /^\?action=(snapshot|stream)$/.test(url.search)
}

function httpRead(method, url) {
  if (method !== 'GET' && method !== 'HEAD') return false
  if (cameraRead(url)) return true
  if (!paths.has(url.pathname)) return false
  if (url.pathname === '/machine/update/status' && url.search) return false
  if (url.pathname === '/server/database/item' && !namespaces.has(url.searchParams.get('namespace'))) return false
  return true
}

function rpcRead(message) {
  if (message === null || typeof message !== 'object' || Array.isArray(message)) return false
  if (message.jsonrpc !== '2.0' || !methods.has(message.method) ||
      !['number', 'string'].includes(typeof message.id)) return false
  const params = message.params ?? {}
  if (typeof params !== 'object' || Array.isArray(params)) return false
  if (message.method === 'machine.update.status' && Object.keys(params).length) return false
  if (['server.database.get_item', 'server.database.item'].includes(message.method) &&
      !namespaces.has(params.namespace)) return false
  if (message.method === 'server.connection.identify' &&
      Object.keys(params).some(key => !['client_name', 'version', 'type', 'url'].includes(key))) return false
  return true
}

module.exports = { cameraRead, httpRead, rpcRead }
