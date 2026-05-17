// content_script.js — runs inside the Meet tab, handles audio capture
let mediaRecorder = null;
let audioStream = null;
let audioContext = null;
let audioChunks = [];
let currentMeetingTitle = "";

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "startRecordingInTab") {
    startRecording(message.streamId, message.meetingTitle)
      .then(() => sendResponse({ success: true }))
      .catch(err => sendResponse({ success: false, error: err.message }));
    return true;
  }

  if (message.action === "stopRecordingInTab") {
    stopRecording();
    sendResponse({ success: true });
    return false;
  }
});

async function startRecording(streamId, meetingTitle) {
  currentMeetingTitle = meetingTitle;
  audioChunks = [];

  // Get the tab audio stream using the streamId from tabCapture
  audioStream = await navigator.mediaDevices.getUserMedia({
    audio: {
      mandatory: {
        chromeMediaSource: "tab",
        chromeMediaSourceId: streamId
      }
    },
    video: false
  });

  // Create AudioContext in the REAL tab — has actual speakers
  audioContext = new AudioContext();
  const source = audioContext.createMediaStreamSource(audioStream);

  // Branch 1 — route to real speakers so user hears the meeting
  source.connect(audioContext.destination);

  // Branch 2 — route to recorder
  const destination = audioContext.createMediaStreamDestination();
  source.connect(destination);

  // Record from the destination branch
  mediaRecorder = new MediaRecorder(destination.stream, { mimeType: "audio/webm" });

  mediaRecorder.ondataavailable = (event) => {
    if (event.data && event.data.size > 0) {
      // Convert blob to base64 to send via chrome.runtime.sendMessage
      const reader = new FileReader();
      reader.onloadend = () => {
        const base64 = reader.result.split(",")[1];
        audioChunks.push(base64);
      };
      reader.readAsDataURL(event.data);
    }
  };

  mediaRecorder.onstop = () => {
    // Send all chunks to background.js for upload
    chrome.runtime.sendMessage({
      action: "audioChunksReady",
      chunks: audioChunks,
      meetingTitle: currentMeetingTitle
    });
    if (audioContext) {
      audioContext.close();
      audioContext = null;
    }
  };

  mediaRecorder.start(5000);
  console.log("ThirdEye: recording started in Meet tab");
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state !== "inactive") {
    mediaRecorder.stop();
  }
  if (audioStream) {
    audioStream.getTracks().forEach(track => track.stop());
    audioStream = null;
  }
  console.log("ThirdEye: recording stopped");
}
