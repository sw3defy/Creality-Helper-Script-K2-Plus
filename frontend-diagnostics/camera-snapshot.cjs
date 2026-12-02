'use strict'

// Keep live video passthrough. Decode one still on demand and share it with
// concurrent callers. An expired or failed capture never returns an old still.
function sharedSnapshot(capture, { ttlMillis = 1000, now = Date.now } = {}) {
  let pending
  let cached
  let expires = 0

  return function snapshot() {
    if (cached && now() < expires) return Promise.resolve(cached)
    if (!pending) {
      pending = Promise.resolve().then(capture).then(jpeg => {
        if (!Buffer.isBuffer(jpeg) || jpeg.length < 4 ||
            jpeg[0] !== 255 || jpeg[1] !== 216 || jpeg.at(-2) !== 255 || jpeg.at(-1) !== 217) {
          throw new Error('No complete JPEG was decoded')
        }
        cached = jpeg
        expires = now() + ttlMillis
        return jpeg
      }).finally(() => { pending = undefined })
    }
    return pending
  }
}

module.exports = { sharedSnapshot }
