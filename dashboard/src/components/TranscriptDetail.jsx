import { createElement as h, useState, useEffect } from 'https://esm.sh/react@18';

function formatDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }) +
    ' at ' + d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
}

export default function TranscriptDetail({ apiKey, backendUrl, jobId, onBack }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    async function fetch_() {
      setLoading(true);
      try {
        const res = await fetch(`${backendUrl}/transcripts/${jobId}`, {
          headers: { 'X-API-Key': apiKey }
        });
        if (!res.ok) throw new Error(`Error ${res.status}`);
        setData(await res.json());
      } catch (e) {
        setError('Failed to load transcript.');
      } finally {
        setLoading(false);
      }
    }
    fetch_();
  }, [jobId]);

  function handleCopy() {
    if (!data?.transcript_text) return;
    navigator.clipboard.writeText(data.transcript_text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  if (loading) return h('div', { className: 'flex items-center justify-center py-32 text-white/30 fade-in' },
    h('div', { className: 'text-center' },
      h('div', { className: 'w-6 h-6 border-2 border-green-400/30 border-t-green-400 rounded-full animate-spin mx-auto mb-3' }),
      h('p', { className: 'text-sm' }, 'Loading transcript...')
    )
  );

  if (error) return h('div', { className: 'fade-in' },
    h('button', { onClick: onBack, className: 'text-white/40 hover:text-white text-sm mb-6 transition-colors' }, '← Back'),
    h('div', { className: 'glass rounded-xl p-6 text-red-400' }, error)
  );

  return h('div', { className: 'fade-in max-w-3xl' },
    h('button', { onClick: onBack, className: 'text-white/40 hover:text-green-400 text-sm mb-6 transition-colors flex items-center gap-2' },
      '← Back to meetings'
    ),
    h('div', { className: 'glass rounded-2xl p-8' },
      h('div', { className: 'mb-6' },
        h('h1', { className: 'text-2xl font-semibold mb-2' }, data?.meeting_title || 'Untitled Meeting'),
        h('div', { className: 'flex items-center gap-4 text-sm text-white/40' },
          h('span', { className: 'mono' }, formatDate(data?.created_at)),
          data?.word_count && h('span', { className: 'mono' }, `${data.word_count} words`)
        )
      ),
      data?.status === 'ERROR'
        ? h('div', { className: 'glass rounded-xl p-4 border border-red-500/20' },
            h('p', { className: 'text-red-400 text-sm font-medium mb-1' }, 'Transcription failed'),
            h('p', { className: 'text-red-400/60 text-sm mono' }, data.error_message)
          )
        : h('div', null,
            h('div', { className: 'flex items-center justify-between mb-3' },
              h('p', { className: 'text-xs text-white/30 uppercase tracking-wider' }, 'Transcript'),
              h('button', {
                onClick: handleCopy,
                className: 'text-xs glass glass-hover px-3 py-1.5 rounded-lg text-white/50 hover:text-white transition-all mono'
              }, copied ? '✓ Copied' : 'Copy')
            ),
            h('div', { className: 'glass rounded-xl p-5 max-h-96 overflow-y-auto' },
              h('pre', { className: 'text-sm text-white/80 mono whitespace-pre-wrap leading-relaxed' },
                data?.transcript_text || 'No transcript available.'
              )
            )
          )
    )
  );
}
