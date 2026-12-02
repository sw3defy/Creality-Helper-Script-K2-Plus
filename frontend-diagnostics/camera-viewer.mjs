// Each viewer owns one peer connection. Retry with a fresh offer after loss;
// an SDP offer or ICE candidate is never replayed into another session.
export function cameraSession({ video, status, url, makePeer, makeSocket,
  createStream, every = setInterval, cancel = clearInterval, now = Date.now,
  observe = null, reloadPlayer = null }) {
  let session
  let generation = 0
  let stopped = false
  let retryAt = 0
  let retryDelay = 500

  function disconnect(current) {
    if (session !== current) return
    session = undefined
    current.socket.close()
    current.peer.close()
    video.srcObject = null
    if (!stopped) {
      status.textContent = 'Reconnecting camera'
      retryAt = now() + retryDelay
      retryDelay = Math.min(8000, retryDelay * 2)
    }
  }

  function mediaFailed(current) {
    if (session !== current) return
    const shouldReload = current.played && reloadPlayer
    disconnect(current)
    if (shouldReload) reloadPlayer()
  }

  function connect() {
    const peer = makePeer()
    const socket = makeSocket(url)
    const current = {peer, socket, generation:++generation, lastAdvance:now(), lastFrame:0,
      answer:false, sampling:false, played:false}
    session = current
    let remoteReady = false
    let offerSent = false
    const waiting = []
    const localCandidates = []
    // Alternative ICE candidates can be unusable on the current interface.
    // Allow the other candidates to connect and let the frame timer detect stalls.
    const addCandidate = candidate => peer.addIceCandidate(candidate).catch(() => {})
    const send = (type, value) => {
      if (session === current && socket.readyState === 1) socket.send(JSON.stringify({type,value}))
    }
    socket.addEventListener('open', async () => {
      try {
        peer.addTransceiver('video', {direction:'recvonly'})
        const offer = await peer.createOffer()
        await peer.setLocalDescription(offer)
        send('webrtc/offer', offer.sdp)
        offerSent = true
        for (const candidate of localCandidates) send('webrtc/candidate', candidate)
      } catch {
        disconnect(current)
      }
    })
    socket.addEventListener('message', async event => {
      if (session !== current) return
      try {
        const message = JSON.parse(event.data)
        switch (message.type) {
          case 'webrtc/answer':
            await peer.setRemoteDescription({type:'answer', sdp:message.value})
            current.answer = true
            remoteReady = true
            for (const candidate of waiting.splice(0)) await addCandidate(candidate)
            break
          case 'webrtc/candidate': {
            const candidate = {candidate:message.value, sdpMid:'0'}
            if (remoteReady) await addCandidate(candidate)
            else if (waiting.length < 24) waiting.push(candidate)
            break
          }
          case 'error':
            disconnect(current)
            break
        }
      } catch {
        disconnect(current)
      }
    })
    const signalingClosed = () => {
      // Signaling is no longer needed once video is flowing. Keep the
      // selected ICE pair until it fails or the frame watchdog expires.
      if (!current.played || peer.connectionState !== 'connected') disconnect(current)
    }
    socket.addEventListener('close', signalingClosed)
    socket.addEventListener('error', signalingClosed)
    peer.addEventListener('icecandidate', event => {
      const candidate = event.candidate?.candidate ?? ''
      if (offerSent) send('webrtc/candidate', candidate)
      else if (localCandidates.length < 24) localCandidates.push(candidate)
    })
    peer.addEventListener('connectionstatechange', () => {
      if (peer.connectionState === 'failed') mediaFailed(current)
    })
    peer.addEventListener('track', event => {
      if (session === current) {
        video.srcObject = createStream(event.track)
        video.play().catch(() => {})
      }
    })
  }

  status.textContent = 'Connecting camera'
  const timer = every(() => {
    if (stopped) return
    if (!session) {
      if (now() >= retryAt) connect()
      return
    }
    const frames = video.getVideoPlaybackQuality().totalVideoFrames
    const current = session
    if (observe && !current.sampling && typeof current.peer.getStats === 'function') {
      current.sampling = true
      void current.peer.getStats().then(stats => {
        if (session !== current) return
        let packets = 0
        let received = 0
        let decoded = 0
        let keyFrames = 0
        let selected = 'unknown'
        for (const entry of stats.values()) {
          if (entry.type === 'inbound-rtp' && entry.kind === 'video') {
            packets += entry.packetsReceived ?? 0
            received += entry.framesReceived ?? 0
            decoded += entry.framesDecoded ?? 0
            keyFrames += entry.keyFramesDecoded ?? 0
          } else if (entry.type === 'transport') {
            const pair = stats.get(entry.selectedCandidatePairId)
            const protocol = stats.get(pair?.localCandidateId)?.protocol
            if (protocol === 'udp' || protocol === 'tcp') selected = protocol
          }
        }
        observe({ generation:current.generation, answer:current.answer,
          ice:current.peer.iceConnectionState, connection:current.peer.connectionState,
          selected, packets, received, decoded, keyFrames, frames,
          width:video.videoWidth, height:video.videoHeight })
      }).catch(() => {}).finally(() => { current.sampling = false })
    }
    if (frames > session.lastFrame && video.videoWidth > 0) {
      session.lastAdvance = now()
      session.played = true
      retryDelay = 500
      status.textContent = 'Live'
    }
    session.lastFrame = frames
    if (now() - session.lastAdvance >= 10000) mediaFailed(session)
  }, 500)
  connect()
  const stop = () => {
    stopped = true
    cancel(timer)
    if (session) disconnect(session)
  }
  return {stop, reconnect:() => { if (!stopped && session) mediaFailed(session) }}
}

if (typeof document !== 'undefined') {
  const url = new URL('/go2rtc/api/ws?src=diagnostic_camera', location.href)
  url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const session = cameraSession({
    video:document.querySelector('video'), status:document.querySelector('[role=status]'),
    url, makePeer:() => new RTCPeerConnection({iceServers:[]}),
    makeSocket:address => new WebSocket(address), createStream:track => new MediaStream([track]),
    observe:document.documentElement.dataset.trace === 'true' ? stats => {
      window.cameraMediaStats = {...stats, documentStart:Math.trunc(performance.timeOrigin)}
    } : null,
    reloadPlayer:() => {
      // Re-create the owned player document after a real media failure.
      // The parent dashboard and its authenticated Moonraker socket stay open.
      const reload = () => {
        session.stop()
        location.reload()
      }
      if (navigator.onLine) reload()
      else window.addEventListener('online', reload, {once:true})
    },
  })
  if (document.documentElement.dataset.trace === 'true') {
    window.disconnectCameraForTrace = session.reconnect
  }
  window.addEventListener('pagehide', session.stop, {once:true})
}
