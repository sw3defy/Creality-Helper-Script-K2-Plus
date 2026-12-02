// Each viewer owns one peer connection. Retry with a fresh offer after loss;
// an SDP offer or ICE candidate is never replayed into another session.
export function cameraSession({ video, status, url, makePeer, makeSocket,
  createStream, every = setInterval, cancel = clearInterval, now = Date.now }) {
  let session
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

  function connect() {
    const peer = makePeer()
    const socket = makeSocket(url)
    const current = {peer, socket, lastAdvance:now(), lastFrame:0}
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
    socket.addEventListener('close', () => disconnect(current))
    socket.addEventListener('error', () => disconnect(current))
    peer.addEventListener('icecandidate', event => {
      const candidate = event.candidate?.candidate ?? ''
      if (offerSent) send('webrtc/candidate', candidate)
      else if (localCandidates.length < 24) localCandidates.push(candidate)
    })
    peer.addEventListener('connectionstatechange', () => {
      if (peer.connectionState === 'failed') disconnect(current)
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
    if (frames > session.lastFrame && video.videoWidth > 0) {
      session.lastAdvance = now()
      retryDelay = 500
      status.textContent = 'Live'
    }
    session.lastFrame = frames
    if (now() - session.lastAdvance >= 10000) disconnect(session)
  }, 500)
  connect()
  return () => {
    stopped = true
    cancel(timer)
    if (session) disconnect(session)
  }
}

if (typeof document !== 'undefined') {
  const url = new URL('/go2rtc/api/ws?src=diagnostic_camera', location.href)
  url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const stop = cameraSession({
    video:document.querySelector('video'), status:document.querySelector('[role=status]'),
    url, makePeer:() => new RTCPeerConnection({iceServers:[]}),
    makeSocket:address => new WebSocket(address), createStream:track => new MediaStream([track]),
  })
  window.addEventListener('pagehide', stop, {once:true})
}
