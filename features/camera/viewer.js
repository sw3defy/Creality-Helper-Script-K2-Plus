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
  let generation = 0;
  let retryCount = 0;
  let stopped = false;
  let parentOrigin = null;
  try {
    const referrer = new URL(document.referrer);
    if (referrer.protocol === location.protocol && referrer.hostname === location.hostname &&
        ["4408", "4409"].includes(referrer.port)) parentOrigin = referrer.origin;
  } catch (_error) { /* Referrer policy may suppress it; fail closed. */ }

  function requestCredential() {
    if (!parentOrigin || window.parent === window) return false;
    const nonce = Array.from(crypto.getRandomValues(new Uint8Array(16)),
      value => value.toString(16).padStart(2, "0")).join("");
    const listener = event => {
      const payload = event.data;
      if (event.source !== window.parent || event.origin !== parentOrigin || !payload ||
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
    window.parent.postMessage({type: "stock-first-camera-auth-request", nonce}, parentOrigin);
    window.setTimeout(() => window.removeEventListener("message", listener), 2500);
    return true;
  }

  function authorizationHeaders() {
    if (!credential || Date.now() - credentialAt > MAX_AUTH_AGE_MS) return null;
    return credential.kind === "bearer"
      ? {Authorization: "Bearer " + credential.value}
      : {"X-Api-Key": credential.value};
  }

  function closePeer() {
    if (peer) {
      peer.onconnectionstatechange = null;
      peer.oniceconnectionstatechange = null;
      peer.getSenders().forEach(sender => { try { sender.track && sender.track.stop(); } catch (_e) {} });
      peer.close();
      peer = null;
    }
    video.srcObject = null;
  }

  function scheduleReconnect(delay, reason) {
    if (stopped || timer) return;
    retryCount += 1;
    delay = Math.min(delay * Math.pow(2, Math.min(retryCount - 1, 4)), 60000);
    message.textContent = reason;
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
        retryCount = 0;
        message.textContent = "Live camera";
        snapshot.disabled = false;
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
        credentials: "omit",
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
      await pc.setRemoteDescription({type: "answer", sdp: answer});
      if (attempt === generation) message.textContent = "Waiting for camera video…";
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
