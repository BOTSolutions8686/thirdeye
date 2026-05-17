import { createElement as h, useState, useEffect } from 'https://esm.sh/react@18';

function StatusBadge({ status }) {
  const classes = {
    COMPLETED: 'status-completed',
    ERROR: 'status-error',
    PENDING: 'status-pending',
    PROCESSING: 'status-processing'
  };
  return h('span', { className: `text-xs px-2 py-0.5 rounded-full mono ${classes[status] || 'status-pending'}` }, status);
}

function formatDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) +
    ' · ' + d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
}

export default function TranscriptList({ apiKey, backendUrl, onSelectTranscript }) {
  const [transcripts, setTranscripts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function fetchTranscripts() {
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`${backendUrl}/transcripts/?limit=50`, {
        headers: { 'X-API-Key': apiKey }
      });
      if (!res.ok) throw new Error(`Error ${res.status}`);
      const data = await res.json();
      setTranscripts(data);
    } catch (e) {
      setError('Failed to load transcripts. Check your connection.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchTranscripts(); }, []);

  if (loading) return h('div', { className: 'flex items-center justify-center py-32 text-white/30 fade-in' },
    h('div', { className: 'text-center' },
      h('div', { className: 'w-6 h-6 border-2 border-green-400/30 border-t-green-400 rounded-full animate-spin mx-auto mb-3' }),
      h('p', { className: 'text-sm' }, 'Loading meetings...')
    )
  );

  return h('div', { className: 'fade-in' },
    h('div', { className: 'flex items-center justify-between mb-6' },
      h('div', null,
        h('h2', { className: 'text-xl font-semibold' }, 'Meetings'),
        h('p', { className: 'text-white/40 text-sm mt-0.5' }, `${transcripts.length} recording${transcripts.length !== 1 ? 's' : ''}`)
      ),
      h('button', {
        onClick: fetchTranscripts,
        className: 'glass glass-hover px-4 py-2 rounded-lg text-sm text-white/60 hover:text-white transition-all'
      }, '↻ Refresh')
    ),
    error && h('div', { className: 'glass rounded-xl p-4 mb-4 border-red-500/20 text-red-400 text-sm' }, error),
    transcripts.length === 0 && !error && h('div', { className: 'text-center py-32 text-white/30' },
      h('p', { className: 'text-4xl mb-4' }, '🎙'),
      h('p', { className: 'font-medium text-white/50' }, 'No recordings yet'),
      h('p', { className: 'text-sm mt-1' }, 'Start a Google Meet and click record in the ThirdEye extension')
    ),
    h('div', { className: 'space-y-3' },
      ...transcripts.map(t =>
        h('div', {
          key: t.job_id,
          onClick: () => onSelectTranscript(t.job_id),
          className: 'glass glass-hover rounded-xl p-5 cursor-pointer transition-all group'
        },
          h('div', { className: 'flex items-start justify-between gap-4' },
            h('div', { className: 'flex-1 min-w-0' },
              h('div', { className: 'flex items-center gap-2 mb-2' },
                h(StatusBadge, { status: t.status })
              ),
              h('h3', { className: 'font-medium text-white group-hover:text-green-400 transition-colors truncate' },
                t.meeting_title || 'Untitled Meeting'
              ),
              h('p', { className: 'text-white/40 text-sm mt-1 mono' }, formatDate(t.created_at))
            ),
            h('div', { className: 'text-right shrink-0' },
              t.word_count && h('p', { className: 'text-white/40 text-sm mono' }, `${t.word_count} words`),
              h('p', { className: 'text-white/20 text-xs mt-1 group-hover:text-green-400/60 transition-colors' }, '→')
            )
          )
        )
      )
    )
  );
}
