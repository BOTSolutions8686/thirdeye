// background.js — ThirdEye service worker (MV3)
const BACKEND_URL = "http://100.72.154.108:8000";
const OFFSCREEN_URL = chrome.runtime.getURL("offscreen.html");

let recordingTabId = null;
let meetingTitle = "";

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  console.log("Background received message:", message.action);
  if (message.action === "startRecording") {
    recordingTabId = message.tabId;
    meetingTitle = message.meetingTitle;
    handleStartRecording(message.tabId, message.meetingTitle, sendResponse);
    return true;
  }

  if (message.action === "stopRecording") {
    handleStopRecording(sendResponse);
    return true;
  }

  // Relay messages from offscreen to popup
  if (message.action === "transcriptReady" || message.action === "transcriptError") {
    chrome.runtime.sendMessage(message).catch(() => {});
    return false;
  }
});

async function hasOffscreenDocument() {
  const contexts = await chrome.runtime.getContexts({
    contextTypes: ["OFFSCREEN_DOCUMENT"]
  });
  return contexts.length > 0;
}

async function handleStartRecording(tabId, meetingTitle, sendResponse) {
  console.log("Starting recording for tabId:", tabId, "title:", meetingTitle);
  try {
    chrome.tabCapture.getMediaStreamId({ targetTabId: tabId }, async (streamId) => {
      if (chrome.runtime.lastError || !streamId) {
        const error = chrome.runtime.lastError
          ? chrome.runtime.lastError.message
          : "Failed to get stream ID";
        sendResponse({ success: false, error: error });
        return;
      }

      // Create offscreen document to do the actual recording
      if (!(await hasOffscreenDocument())) {
        await chrome.offscreen.createDocument({
          url: OFFSCREEN_URL,
          reasons: ["USER_MEDIA"],
          justification: "Record Google Meet audio for transcription"
        });
      }

      // Send stream ID to offscreen document
      chrome.runtime.sendMessage({
        action: "startRecordingOffscreen",
        streamId: streamId,
        meetingTitle: meetingTitle
      });

      sendResponse({ success: true });
    });
  } catch (err) {
    sendResponse({ success: false, error: err.message });
  }
}

async function handleStopRecording(sendResponse) {
  chrome.runtime.sendMessage({ action: "stopRecordingOffscreen" });
  chrome.storage.local.set({ thirdeye_recording: false });
  if (sendResponse) sendResponse({ success: true });
}
