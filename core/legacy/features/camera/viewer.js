"use strict";
(() => {
  const video = document.getElementById("camera");
  const message = document.getElementById("message");
  const snapshot = document.getElementById("snapshot");
  const MAX_AUTH_AGE_MS = 60 * 1000;
  let credential = null;
  let credentialAt = 0;
  let peer = null;
  let timer = 0;
  let mediaWatchdog = 0;
  let lastPlaybackTime = 0;
  let lastPlaybackAt = 0;
  let lastSnapshotAt = 0;
  let cameraSession = null;
  let generation = 0;
  let retryCount = 0;
  let stopped = false;

  function isAllowedParentOrigin(value) {
    try {
      const origin = new URL(value);
      return origin.protocol === location.protocol &&
        origin.hostname === location.hostname &&
        ["4408", "4409"].includes(origin.port) &&
        !origin.username && !origin.password;
    } catch (_error) { return false; }
  }

  function requestCredential() {
    if (window.parent === window) return false;
    const nonce = Array.from(crypto.getRandomValues(new Uint8Array(16)),
      value => value.toString(16).padStart(2, "0")).join("");
    const listener = event => {
      const payload = event.data;
      if (event.source !== window.parent || !isAllowedParentOrigin(event.origin) || !payload ||
          payload.type !== "stock-first-camera-auth-response" || payload.nonce !== nonce ||
          !payload.credential || !["bearer", "api-key"].includes(payload.credential.kind) ||
          typeof payload.credential.value !== "string" ||
          payload.credential.value.length > 8192 || /[\r\n]/.test(payload.credential.value)) return;
      window.removeEventListener("message", listener);
      credential = payload.credential;
      credentialAt = Date.now();
      connect();
    };
    window.addEventListener("message", listener);
    // Referrer data is intentionally suppressed. This request contains only a
    // nonce; the parent validates the exact iframe and replies to its precise
    // origin. The response is accepted only from Fluidd or Mainsail on this host.
    window.parent.postMessage({type: "stock-first-camera-auth-request", nonce}, "*");
    window.setTimeout(() => window.removeEventListener("message", listener), 2500);
    return true;
  }

  function authorizationHeaders() {
    if (!credential || Date.now() - credentialAt > MAX_AUTH_AGE_MS) return null;
    return credential.kind === "bearer"
      ? {Authorization: "Bearer " + credential.value}
      : {"X-Api-Key": credential.value};
  }

  function publishSnapshot(attempt) {
    const now = Date.now();
    if (attempt !== generation || !cameraSession ||
        now - lastSnapshotAt < 5000 || video.readyState < 2 ||
        !video.videoWidth || !video.videoHeight) return;
    const headers = authorizationHeaders();
    if (!headers) return;
    lastSnapshotAt = now;
    const canvas = document.createElement("canvas");
    canvas.width = Math.min(video.videoWidth, 640);
    canvas.height = Math.max(1, Math.round(video.videoHeight *
      canvas.width / video.videoWidth));
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(async blob => {
      if (!blob || attempt !== generation || !cameraSession) return;
      const currentHeaders = authorizationHeaders();
      if (!currentHeaders) return;
      currentHeaders["Content-Type"] = "image/jpeg";
      currentHeaders["X-StockFirst-Camera-Session"] = cameraSession;
      try {
        const response = await fetch("/snapshot-frame", {
          method: "POST", headers: currentHeaders, body: blob,
          cache: "no-store", credentials: "same-origin", redirect: "error"
        });
        if (response.status === 401 && attempt === generation) {
          credential = null;
          cameraSession = null;
          scheduleReconnect(3000, "Camera authorization expired; reconnecting…");
        }
      } catch (_error) { /* A transient snapshot failure does not stop live video. */ }
    }, "image/jpeg", 0.78);
  }

  function closePeer() {
    if (mediaWatchdog) window.clearInterval(mediaWatchdog);
    mediaWatchdog = 0;
    cameraSession = null;
    if (peer) {
      peer.onconnectionstatechange = null;
      peer.oniceconnectionstatechange = null;
      peer.getSenders().forEach(sender => { try { sender.track && sender.track.stop(); } catch (_e) {} });
      peer.close();
      peer = null;
    }
    video.srcObject = null;
  }

  function startMediaWatchdog(attempt) {
    if (mediaWatchdog) window.clearInterval(mediaWatchdog);
    lastPlaybackTime = Number(video.currentTime) || 0;
    lastPlaybackAt = Date.now();
    mediaWatchdog = window.setInterval(() => {
      if (stopped || attempt !== generation || !peer) {
        window.clearInterval(mediaWatchdog);
        mediaWatchdog = 0;
        return;
      }
      const current = Number(video.currentTime) || 0;
      if (video.readyState >= 2 && current > lastPlaybackTime + 0.05) {
        lastPlaybackTime = current;
        lastPlaybackAt = Date.now();
        retryCount = 0;
        snapshot.disabled = false;
        message.textContent = "Live camera";
        publishSnapshot(attempt);
      } else if (Date.now() - lastPlaybackAt >= 15000) {
        scheduleReconnect(3000, "Camera video stalled; reconnecting…");
      }
    }, 2500);
  }

  function scheduleReconnect(delay, reason) {
    if (stopped || timer) return;
    retryCount += 1;
    delay = Math.min(delay * Math.pow(2, Math.min(retryCount - 1, 4)), 60000);
    message.textContent = reason;
    snapshot.disabled = true;
    closePeer();
    timer = window.setTimeout(() => {
      timer = 0;
      if (!credential || Date.now() - credentialAt > MAX_AUTH_AGE_MS) {
        requestCredential();
      } else {
        connect();
      }
    }, delay);
  }

  function waitForIce(pc, attempt) {
    return new Promise((resolve, reject) => {
      if (pc.iceGatheringState === "complete") return resolve();
      const timeout = window.setTimeout(() => {
        pc.removeEventListener("icegatheringstatechange", check);
        reject(new Error("Camera ICE negotiation timed out"));
      }, 10000);
      function check() {
        if (pc.iceGatheringState !== "complete") return;
        window.clearTimeout(timeout);
        pc.removeEventListener("icegatheringstatechange", check);
        if (attempt !== generation) return reject(new Error("Camera session replaced"));
        resolve();
      }
      pc.addEventListener("icegatheringstatechange", check);
    });
  }

  async function connect() {
    if (stopped || peer) return;
    const headers = authorizationHeaders();
    if (!headers) {
      message.textContent = "Waiting for native frontend authorization…";
      requestCredential();
      return;
    }
    const attempt = ++generation;
    const pc = new RTCPeerConnection({iceServers: []});
    peer = pc;
    pc.addTransceiver("video", {direction: "recvonly"});
    pc.ontrack = event => {
      if (attempt !== generation) return;
      video.srcObject = event.streams[0] || new MediaStream([event.track]);
      video.play().then(() => {
        message.textContent = "Waiting for camera video…";
      }).catch(() => { message.textContent = "Camera playback needs browser permission"; });
    };
    pc.onconnectionstatechange = () => {
      if (["failed", "closed"].includes(pc.connectionState))
        scheduleReconnect(5000, "Camera connection interrupted; reconnecting…");
      else if (pc.connectionState === "connected") message.textContent = "Connecting video…";
    };
    pc.oniceconnectionstatechange = () => {
      if (["failed", "closed"].includes(pc.iceConnectionState))
        scheduleReconnect(5000, "Camera signaling interrupted; reconnecting…");
    };
    try {
      const offer = await pc.createOffer();
      if (attempt !== generation) return;
      await pc.setLocalDescription(offer);
      await waitForIce(pc, attempt);
      if (attempt !== generation) return;
      const response = await fetch("/webrtc", {
        method: "POST",
        headers: Object.assign({"Content-Type": "application/sdp",
                                "Accept": "application/sdp"}, headers),
        body: pc.localDescription.sdp,
        cache: "no-store",
        credentials: "same-origin",
        redirect: "error"
      });
      if (response.status === 401) {
        credential = null;
        scheduleReconnect(5000, "Native authorization expired; reconnecting…");
        return;
      }
      if (!response.ok) throw new Error("Camera signaling returned HTTP " + response.status);
      const answer = await response.text();
      if (!answer.startsWith("v=")) throw new Error("Camera signaling response is invalid");
      const sessionHeader = response.headers.get("X-StockFirst-Camera-Session");
      if (!sessionHeader || !/^[A-Za-z0-9_-]{43}$/.test(sessionHeader))
        throw new Error("Camera snapshot session is unavailable");
      cameraSession = sessionHeader;
      await pc.setRemoteDescription({type: "answer", sdp: answer});
      if (attempt === generation) {
        message.textContent = "Waiting for camera video…";
        startMediaWatchdog(attempt);
      }
    } catch (error) {
      if (attempt !== generation) return;
      // A transport failure may have reached go2rtc. Do not retry this offer;
      // close the local peer and schedule one new, distinct session.
      scheduleReconnect(8000, "Camera connection failed; retrying…");
    }
  }

  snapshot.addEventListener("click", () => {
    if (!video.videoWidth || !video.videoHeight || video.readyState < 2) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    canvas.toBlob(blob => {
      if (!blob) return;
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "k2plus-camera.jpg";
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(link.href), 5000);
    }, "image/jpeg", 0.9);
  });

  window.addEventListener("pagehide", () => {
    stopped = true;
    if (timer) window.clearTimeout(timer);
    closePeer();
    credential = null;
  });

  if (!requestCredential()) message.textContent = "Open this camera from an authenticated Fluidd or Mainsail session";
})();
