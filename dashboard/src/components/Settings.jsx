import { createElement as h, useState } from 'https://esm.sh/react@18';

export default function Settings({ apiKey, backendUrl, onSave }) {
  const [url, setUrl] = useState(backendUrl);
  const [key, setKey] = useState(apiKey);
  const [showKey, setShowKey] = useState(false);
  const [saved, setSaved] = useState(false);
  const [copiedKey, setCopiedKey] = useState(false);
  const [copiedUrl, setCopiedUrl] = useState(false);

  function handleSave() {
    localStorage.setItem('thirdeye_api_key', key);
    localStorage.setItem('thirdeye_backend_url', url);
    onSave(key, url);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  }

  function copyToClipboard(text, setCopied) {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return h('div', { className: 'fade-in max-w-2xl' },
    h('div', { className: 'mb-8' },
      h('h2', { className: 'text-xl font-semibold' }, 'Settings'),
      h('p', { className: 'text-white/40 text-sm mt-1' }, 'Manage your ThirdEye connection and API credentials')
    ),

    // Connection settings
    h('div', { className: 'glass rounded-2xl p-6 mb-4' },
      h('h3', { className: 'font-medium mb-4 text-white/80' }, 'Connection'),
      h('div', { className: 'space-y-4' },
        h('div', null,
          h('label', { className: 'text-xs text-white/40 uppercase tracking-wider mb-2 block' }, 'Backend URL'),
          h('input', {
            type: 'text',
            value: url,
            onChange: e => setUrl(e.target.value),
            className: 'w-full glass rounded-lg px-4 py-3 text-sm mono outline-none transition-all'
          })
        ),
        h('div', null,
          h('label', { className: 'text-xs text-white/40 uppercase tracking-wider mb-2 block' }, 'API Key'),
          h('div', { className: 'flex gap-2' },
            h('input', {
              type: showKey ? 'text' : 'password',
              value: key,
              onChange: e => setKey(e.target.value),
              className: 'flex-1 glass rounded-lg px-4 py-3 text-sm mono outline-none transition-all'
            }),
            h('button', {
              onClick: () => setShowKey(!showKey),
              className: 'glass glass-hover px-4 py-3 rounded-lg text-sm text-white/50 hover:text-white transition-all'
            }, showKey ? 'Hide' : 'Show')
          )
        ),
        h('button', {
          onClick: handleSave,
          className: 'accent-bg text-black font-semibold px-6 py-2.5 rounded-lg text-sm hover:opacity-90 transition-all'
        }, saved ? '✓ Saved' : 'Save Changes')
      )
    ),

    // Extension setup
    h('div', { className: 'glass rounded-2xl p-6' },
      h('h3', { className: 'font-medium mb-1 text-white/80' }, 'Chrome Extension Setup'),
      h('p', { className: 'text-white/40 text-sm mb-5' }, 'Use these values to configure the ThirdEye Chrome extension'),
      h('div', { className: 'space-y-3' },
        h('div', null,
          h('p', { className: 'text-xs text-white/40 uppercase tracking-wider mb-2' }, 'Backend URL'),
          h('div', { className: 'glass rounded-lg px-4 py-3 flex items-center justify-between' },
            h('code', { className: 'text-sm mono text-green-400 truncate flex-1 mr-3' }, backendUrl),
            h('button', {
              onClick: () => copyToClipboard(backendUrl, setCopiedUrl),
              className: 'text-xs text-white/40 hover:text-white transition-all shrink-0 mono'
            }, copiedUrl ? '✓' : 'Copy')
          )
        ),
        h('div', null,
          h('p', { className: 'text-xs text-white/40 uppercase tracking-wider mb-2' }, 'API Key'),
          h('div', { className: 'glass rounded-lg px-4 py-3 flex items-center justify-between' },
            h('code', { className: 'text-sm mono text-green-400 truncate flex-1 mr-3' },
              apiKey.substring(0, 8) + '••••••••••••••••'
            ),
            h('button', {
              onClick: () => copyToClipboard(apiKey, setCopiedKey),
              className: 'text-xs text-white/40 hover:text-white transition-all shrink-0 mono'
            }, copiedKey ? '✓' : 'Copy')
          )
        )
      )
    )
  );
}
