import { createElement as h, useState, useEffect } from 'https://esm.sh/react@18';
import TranscriptList from './components/TranscriptList.jsx';
import TranscriptDetail from './components/TranscriptDetail.jsx';
import Settings from './components/Settings.jsx';
import Setup from './components/Setup.jsx';

export default function App() {
  const [apiKey, setApiKey] = useState('');
  const [backendUrl, setBackendUrl] = useState('');
  const [view, setView] = useState('transcripts');
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [isSetup, setIsSetup] = useState(false);

  useEffect(() => {
    const key = localStorage.getItem('thirdeye_api_key');
    const url = localStorage.getItem('thirdeye_backend_url');
    if (key && url) {
      setApiKey(key);
      setBackendUrl(url);
      setIsSetup(true);
    }
  }, []);

  function handleSetup(key, url) {
    localStorage.setItem('thirdeye_api_key', key);
    localStorage.setItem('thirdeye_backend_url', url);
    setApiKey(key);
    setBackendUrl(url);
    setIsSetup(true);
  }

  function handleSaveSettings(key, url) {
    localStorage.setItem('thirdeye_api_key', key);
    localStorage.setItem('thirdeye_backend_url', url);
    setApiKey(key);
    setBackendUrl(url);
  }

  function handleSelectTranscript(jobId) {
    setSelectedJobId(jobId);
    setView('detail');
  }

  function handleBack() {
    setView('transcripts');
    setSelectedJobId(null);
  }

  if (!isSetup) {
    return h(Setup, { onSetup: handleSetup });
  }

  return h('div', { className: 'min-h-screen' },
    // Header
    h('header', { className: 'glass border-b border-white/8 sticky top-0 z-50' },
      h('div', { className: 'max-w-6xl mx-auto px-6 py-4 flex items-center justify-between' },
        h('div', { className: 'flex items-center gap-3' },
          h('div', { className: 'w-8 h-8 rounded-lg accent-bg flex items-center justify-center text-black font-bold text-sm' }, '3E'),
          h('span', { className: 'font-semibold text-lg tracking-tight' }, 'ThirdEye')
        ),
        h('nav', { className: 'flex items-center gap-1' },
          h('button', {
            onClick: () => setView('transcripts'),
            className: `px-4 py-2 rounded-lg text-sm font-medium transition-all ${view === 'transcripts' || view === 'detail' ? 'accent-bg text-black' : 'text-white/60 hover:text-white hover:bg-white/5'}`
          }, 'Meetings'),
          h('button', {
            onClick: () => setView('settings'),
            className: `px-4 py-2 rounded-lg text-sm font-medium transition-all ${view === 'settings' ? 'accent-bg text-black' : 'text-white/60 hover:text-white hover:bg-white/5'}`
          }, 'Settings')
        )
      )
    ),
    // Content
    h('main', { className: 'max-w-6xl mx-auto px-6 py-8' },
      view === 'transcripts' && h(TranscriptList, { apiKey, backendUrl, onSelectTranscript: handleSelectTranscript }),
      view === 'detail' && h(TranscriptDetail, { apiKey, backendUrl, jobId: selectedJobId, onBack: handleBack }),
      view === 'settings' && h(Settings, { apiKey, backendUrl, onSave: handleSaveSettings })
    )
  );
}
