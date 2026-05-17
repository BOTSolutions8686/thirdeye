import { createElement as h, useState } from 'https://esm.sh/react@18';

export default function Setup({ onSetup }) {
  const [url, setUrl] = useState('http://localhost:8000');
  const [key, setKey] = useState('thirdeye-internal-key-change-me');
  const [error, setError] = useState('');
  const [testing, setTesting] = useState(false);

  async function handleSubmit() {
    if (!url || !key) { setError('Both fields are required.'); return; }
    setTesting(true);
    setError('');
    try {
      const res = await fetch(`${url.replace(/\/$/, '')}/health`);
      if (!res.ok) throw new Error('Backend not reachable');
      onSetup(key, url.replace(/\/$/, ''));
    } catch (e) {
      setError('Cannot reach backend. Check the URL and make sure the server is running.');
    } finally {
      setTesting(false);
    }
  }

  return h('div', { className: 'min-h-screen flex items-center justify-center p-6' },
    h('div', { className: 'glass rounded-2xl p-8 w-full max-w-md fade-in' },
      h('div', { className: 'flex items-center gap-3 mb-8' },
        h('div', { className: 'w-10 h-10 rounded-xl accent-bg flex items-center justify-center text-black font-bold' }, '3E'),
        h('div', null,
          h('h1', { className: 'font-semibold text-xl' }, 'ThirdEye'),
          h('p', { className: 'text-white/40 text-sm' }, 'Meeting Intelligence')
        )
      ),
      h('h2', { className: 'text-lg font-medium mb-1' }, 'Connect to your backend'),
      h('p', { className: 'text-white/50 text-sm mb-6' }, 'Enter your ThirdEye backend URL and API key to get started.'),
      h('div', { className: 'space-y-4' },
        h('div', null,
          h('label', { className: 'text-xs text-white/50 uppercase tracking-wider mb-2 block' }, 'Backend URL'),
          h('input', {
            type: 'text',
            value: url,
            onChange: e => setUrl(e.target.value),
            className: 'w-full glass rounded-lg px-4 py-3 text-sm mono outline-none focus:border-green-400/50 transition-all',
            placeholder: 'http://localhost:8000'
          })
        ),
        h('div', null,
          h('label', { className: 'text-xs text-white/50 uppercase tracking-wider mb-2 block' }, 'API Key'),
          h('input', {
            type: 'password',
            value: key,
            onChange: e => setKey(e.target.value),
            className: 'w-full glass rounded-lg px-4 py-3 text-sm mono outline-none focus:border-green-400/50 transition-all',
            placeholder: 'Your API key'
          })
        ),
        error && h('p', { className: 'text-red-400 text-sm' }, error),
        h('button', {
          onClick: handleSubmit,
          disabled: testing,
          className: 'w-full accent-bg text-black font-semibold py-3 rounded-lg text-sm hover:opacity-90 transition-all disabled:opacity-50'
        }, testing ? 'Connecting...' : 'Connect')
      )
    )
  );
}
