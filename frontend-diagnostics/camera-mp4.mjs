// H.264 remains encoded by the native camera. The relay only repackages it.
function waitFor(target, event, signal) {
  return new Promise((resolve, reject) => {
    const cleanup = () => {
      target.removeEventListener(event, complete)
      target.removeEventListener('error', fail)
      signal.removeEventListener('abort', fail)
    }
    const complete = () => { cleanup(); resolve() }
    const fail = () => { cleanup(); reject(new Error('Media session closed')) }
    if (signal.aborted) return fail()
    target.addEventListener(event, complete, {once:true})
    target.addEventListener('error', fail, {once:true})
    signal.addEventListener('abort', fail, {once:true})
  })
}

export async function playMp4(video, signal, mediaUrl = '/stock-first-camera/stream.mp4') {
  const media = new MediaSource()
  const objectUrl = URL.createObjectURL(media)
  let reader
  try {
    const open = waitFor(media, 'sourceopen', signal)
    video.src = objectUrl
    await open
    const reply = await fetch(mediaUrl, {signal, cache:'no-store', redirect:'error'})
    const mime = reply.headers.get('content-type')
    if (!reply.ok || !reply.body ||
        !/^video\/mp4;\s*codecs="avc1\.[a-f\d]{6}"$/i.test(mime ?? '') ||
        !MediaSource.isTypeSupported(mime)) {
      throw new Error('Unsupported or unavailable camera stream')
    }
    const buffer = media.addSourceBuffer(mime)
    reader = reply.body.getReader()
    video.play().catch(() => {})
    while (!signal.aborted) {
      const {done, value} = await reader.read()
      if (done) return
      buffer.appendBuffer(value)
      await waitFor(buffer, 'updateend', signal)
      if (buffer.buffered.length && video.currentTime - buffer.buffered.start(0) > 8) {
        buffer.remove(buffer.buffered.start(0), video.currentTime - 4)
        await waitFor(buffer, 'updateend', signal)
      }
    }
  } finally {
    if (reader) void reader.cancel().catch(() => {})
    video.removeAttribute('src')
    video.load()
    URL.revokeObjectURL(objectUrl)
  }
}

export function watchMp4(video, status, play = playMp4) {
  const lifetime = new AbortController()
  let attempt
  let backoff = 500
  let retryAt = 0
  let lastAdvance = 0
  let frameCount = 0
  status.textContent = 'Connecting camera'
  function start() {
    attempt = new AbortController()
    lastAdvance = Date.now()
    frameCount = video.getVideoPlaybackQuality().totalVideoFrames
    const signal = AbortSignal.any([attempt.signal, lifetime.signal])
    void play(video, signal).catch(() => {}).finally(() => {
      attempt = undefined
      if (!lifetime.signal.aborted) {
        retryAt = Date.now() + backoff
        backoff = Math.min(backoff * 2, 8000)
        status.textContent = 'Reconnecting camera'
      }
    })
  }
  const timer = setInterval(() => {
    if (!attempt) {
      if (Date.now() >= retryAt) start()
      return
    }
    const current = video.getVideoPlaybackQuality().totalVideoFrames
    if (current > frameCount && video.videoWidth > 0) {
      lastAdvance = Date.now()
      backoff = 500
      status.textContent = 'Live'
    }
    frameCount = current
    if (Date.now() - lastAdvance >= 10000) attempt.abort()
  }, 500)
  start()
  return () => {
    clearInterval(timer)
    lifetime.abort()
  }
}

if (typeof document !== 'undefined') {
  const stop = watchMp4(document.querySelector('video'), document.querySelector('[role=status]'))
  window.addEventListener('pagehide', stop, {once:true})
}
