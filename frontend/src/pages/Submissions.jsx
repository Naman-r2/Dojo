import { Link } from 'react-router-dom';
import api from '../api';
import { useAsync } from '../hooks';
import { Card, EmptyState, ErrorBox, PageLoader, StatusBadge, formatDate } from '../components/ui';

export default function SubmissionsPage() {
  const { data: submissions, error, loading, reload } = useAsync(() => api.getMySubmissions(), []);

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-6 flex items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Your submissions</h1>
          <p className="mt-1 text-ink-300">Every push to a challenge repository, with its score and feedback.</p>
        </div>
        <button onClick={reload} className="text-sm text-copper-300 hover:underline">Refresh</button>
      </div>

      {loading && <PageLoader />}
      {error && <ErrorBox message={error} onRetry={reload} />}
      {submissions && submissions.length === 0 && (
        <EmptyState title="No submissions yet">Push to one of your challenge repositories and it will be evaluated here.</EmptyState>
      )}

      <div className="space-y-4">
        {submissions && submissions.map((s) => (
          <Card key={s.id} className="p-5">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
              <span className="font-mono text-2xl text-copper-300">
                {s.status === 'completed' ? s.score : '—'}<span className="text-sm text-ink-400"> / 100</span>
              </span>
              <StatusBadge status={s.status} />
              <span className="ml-auto text-xs text-ink-400">{formatDate(s.processed_at || s.created_at)}</span>
            </div>
            <p className="mt-3 break-all font-mono text-xs text-ink-400">
              {s.repo_name} @ {s.commit_hash.slice(0, 7)}{s.commit_message ? ` — ${s.commit_message.split('\n')[0]}` : ''}
            </p>
            {s.feedback && <p className="mt-3 whitespace-pre-wrap text-sm text-ink-300">{s.feedback}</p>}
            {s.status === 'pending' && <p className="mt-3 text-sm text-ink-300">Being evaluated. Refresh in a moment.</p>}
            <Link to={`/challenges/${s.challenge_id}`} className="mt-3 inline-block text-sm text-copper-300 hover:underline">Open challenge</Link>
          </Card>
        ))}
      </div>
    </div>
  );
}
