// offscreen.js — runs in offscreen document, handles actual MediaRecorder
const BACKEND_URL = "http://100.72.154.108:8000";

let mediaRecorder = null;
let audioStream = null;
let audioChunks = [];
let currentMeetingTitle = "";

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "startRecordingOffscreen") {
    startRecording(message.streamId, message.meetingTitle);
    return false;
  }

  if (message.action === "stopRecordingOffscreen") {
    stopRecording();
    return false;
  }
});

async function startRecording(streamId, meetingTitle) {
  currentMeetingTitle = meetingTitle;
  audioChunks = [];

  try {
    audioStream = await navigator.mediaDevices.getUserMedia({
      audio: {
        mandatory: {
          chromeMediaSource: "tab",
          chromeMediaSourceId: streamId
        }
      },
      video: false
    });

    // Record directly from the captured stream — no Web Audio split
    // Web Audio destination stream is silent in offscreen context
    mediaRecorder = new MediaRecorder(audioStream, { mimeType: "audio/webm" });

    mediaRecorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) {
        audioChunks.push(event.data);
      }
    };

    mediaRecorder.onstop = () => {
      uploadRecording(audioChunks, currentMeetingTitle);
    };

    mediaRecorder.start(5000);
    console.log("ThirdEye offscreen: recording started");

  } catch (err) {
    console.error("ThirdEye offscreen: start error", err);
    chrome.runtime.sendMessage({
      action: "transcriptError",
      jobId: null,
      error: err.message
    });
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state !== "inactive") {
    mediaRecorder.stop();
  }
  if (audioStream) {
    audioStream.getTracks().forEach(track => track.stop());
    audioStream = null;
  }
  console.log("ThirdEye offscreen: recording stopped");
}

async function uploadRecording(chunks, meetingTitle) {
  try {
    const blob = new Blob(chunks, { type: "audio/webm" });
    console.log("ThirdEye offscreen: uploading", blob.size, "bytes");

    const jobRes = await fetch(`${BACKEND_URL}/jobs/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ meeting_title: meetingTitle || "Meet Recording" })
    });

    if (!jobRes.ok) throw new Error("Failed to create job");
    const job = await jobRes.json();
    const jobId = job.id;

    const formData = new FormData();
    formData.append("file", blob, "recording.webm");

    const uploadRes = await fetch(`${BACKEND_URL}/jobs/${jobId}/upload`, {
      method: "POST",
      body: formData
    });

    if (!uploadRes.ok) throw new Error("Failed to upload audio");
    console.log("ThirdEye offscreen: upload complete, job", jobId);

    pollJobStatus(jobId);

  } catch (err) {
    console.error("ThirdEye offscreen: upload error", err);
    chrome.runtime.sendMessage({
      action: "transcriptError",
      jobId: null,
      error: err.message
    });
  }
}

async function pollJobStatus(jobId) {
  const maxAttempts = 40;
  let attempts = 0;

  const poll = async () => {
    if (attempts >= maxAttempts) {
      chrome.runtime.sendMessage({
        action: "transcriptError",
        jobId: jobId,
        error: "Transcription timed out after 10 minutes"
      });
      return;
    }
    attempts++;
    try {
      const res = await fetch(`${BACKEND_URL}/jobs/${jobId}/status`);
      const data = await res.json();

      if (data.status === "COMPLETED") {
        chrome.runtime.sendMessage({
          action: "transcriptReady",
          jobId: jobId,
          transcript: data.transcript_text
        });
        return;
      }

      if (data.status === "ERROR") {
        chrome.runtime.sendMessage({
          action: "transcriptError",
          jobId: jobId,
          error: data.error_message || "Transcription failed"
        });
        return;
      }

      setTimeout(poll, 15000);
    } catch (err) {
      console.error("ThirdEye offscreen: poll error", err);
      setTimeout(poll, 15000);
    }
  };

  setTimeout(poll, 15000);
}
