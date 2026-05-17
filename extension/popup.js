// popup.js
const STORAGE_KEY = "thirdeye_recording";

window.addEventListener('load', () => {
  // Check actual recording state from storage, not memory
  chrome.storage.local.get([STORAGE_KEY], (result) => {
    if (result[STORAGE_KEY] === true) {
      setRecordingState();
    } else {
      checkCurrentTab();
    }
  });
});

function checkCurrentTab() {
  chrome.tabs.query({ currentWindow: true, active: true }, (tabs) => {
    const tab = tabs[0];
    if (tab && tab.url && tab.url.includes("meet.google.com")) {
      setMeetState();
    } else {
      setNoMeetState();
    }
  });
}

function setNoMeetState() {
  document.getElementById('status-text').textContent = "Open a Google Meet to start recording";
  document.getElementById('meeting-info').style.display = 'none';
  const btn = document.getElementById('action-btn');
  btn.disabled = true;
  btn.textContent = "Start Recording";
  btn.className = '';
}

function setMeetState() {
  document.getElementById('status-text').textContent = "Ready to record";
  document.getElementById('meeting-info').style.display = 'block';
  const btn = document.getElementById('action-btn');
  btn.disabled = false;
  btn.textContent = "Start Recording";
  btn.className = 'green';
}

function setRecordingState() {
  document.getElementById('status-text').textContent = "Recording...";
  document.getElementById('meeting-info').style.display = 'none';
  const btn = document.getElementById('action-btn');
  btn.disabled = false;
  btn.textContent = "Stop Recording";
  btn.className = 'red';
}

document.getElementById('action-btn').addEventListener('click', () => {
  chrome.storage.local.get([STORAGE_KEY], (result) => {
    if (result[STORAGE_KEY] === true) {
      stopRecording();
    } else {
      startRecording();
    }
  });
});

function startRecording() {
  chrome.tabs.query({ currentWindow: true, active: true }, (tabs) => {
    const tab = tabs[0];
    const titleInput = document.getElementById('meeting-title');
    const meetingTitle = titleInput.value.trim() || "Meet Recording";

    chrome.storage.local.set({ current_meeting_title: meetingTitle });

    chrome.runtime.sendMessage(
      { action: "startRecording", tabId: tab.id, meetingTitle: meetingTitle },
      (response) => {
        if (chrome.runtime.lastError) {
          // Popup may have closed — ignore, recording may still be starting
          return;
        }
        if (response && response.success) {
          chrome.storage.local.set({ [STORAGE_KEY]: true });
          setRecordingState();
        } else {
          const error = response ? response.error : "Unknown error";
          document.getElementById('status-text').textContent = "Error: " + error;
        }
      }
    );
  });
}

function stopRecording() {
  chrome.runtime.sendMessage({ action: "stopRecording" }, (response) => {
    chrome.storage.local.set({ [STORAGE_KEY]: false });
    setMeetState();
    document.getElementById('status-text').textContent = "Processing transcript...";
  });
}

// Listen for transcript completion messages from background
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "transcriptReady") {
    chrome.storage.local.set({ [STORAGE_KEY]: false });
    document.getElementById('status-text').textContent = "✓ Transcript ready (Job " + message.jobId + ")";
    sendResponse({ received: true });
  } else if (message.action === "transcriptError") {
    chrome.storage.local.set({ [STORAGE_KEY]: false });
    document.getElementById('status-text').textContent = "Error: " + message.error;
    sendResponse({ received: true });
  }
  return true;
});
