import { useState } from 'react';
import Markdown from 'react-markdown';
import { Link, useParams } from 'react-router-dom';
import api from '../api';
import { useAsync, useNow } from '../hooks';
import {
  ArrowLeftIcon, Card, ClockIcon, CopyButton, DifficultyBadge, ErrorBox, PageLoader, StatusBadge, formatDate,
} from '../components/ui';

function Countdown({ deadline }) {
  const now = useNow();
  const remaining = new Date(deadline).getTime() - now;
  if (remaining <= 0) {
    return <span className="text-ink-400">Closed {formatDate(deadline)}</span>;
  }
  const total = Math.floor(remaining / 1000);
  const pad = (n) => String(n).padStart(2, '0');
  return (
    <span className="font-mono text-copper-300">
      {pad(Math.floor(total / 3600))}:{pad(Math.floor((total % 3600) / 60))}:{pad(total % 60)} left
    </span>
  );
}

function TestCases({ testcases }) {
  // Challenges generated before the LangGraph pipeline stored free text instead of a list.
  if (!Array.isArray(testcases)) {
    return <pre className="whitespace-pre-wrap rounded-lg border border-ink-700 bg-ink-950 p-4 font-mono text-sm text-ink-300">{typeof testcases === 'string' ? testcases : JSON.stringify(testcases, null, 2)}</pre>;
  }
  return (
    <ol className="space-y-3">
      {testcases.map((tc, i) => (
        <li key={tc.name || i} className="rounded-lg border border-ink-700 p-4">
          <p className="font-mono text-sm text-copper-300">{i + 1}. {tc.name}</p>
          <p className="mt-1 text-sm text-cream">{tc.description}</p>
          <dl className="mt-3 grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[5rem_1fr]">
            <dt className="text-ink-400">Steps</dt><dd className="whitespace-pre-wrap text-ink-300">{tc.steps}</dd>
            <dt className="text-ink-400">Expected</dt><dd className="whitespace-pre-wrap text-ink-300">{tc.expected}</dd>
          </dl>
        </li>
      ))}
    </ol>
  );
}

function Sidebar({ challenge, repo, submissions }) {
  return (
    <aside className="space-y-4">
      <Card className="p-5">
        <h2 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-ink-400">
          <ClockIcon className="w-4 h-4" />Deadline
        </h2>
        <p className="mt-2 text-lg">{challenge.deadline ? <Countdown deadline={challenge.deadline} /> : <span className="text-ink-400">No deadline</span>}</p>
      </Card>

      <Card className="p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-ink-400">Your repository</h2>
        {repo?.clone_url ? (
          <>
            <p className="mt-2 break-all font-mono text-sm">{repo.repo_name}</p>
            <div className="mt-3 flex items-center justify-between gap-2 rounded-lg bg-ink-950 px-3 py-2">
              <code className="truncate font-mono text-xs text-ink-300">git clone {repo.clone_url}</code>
              <CopyButton text={`git clone ${repo.clone_url}`} />
            </div>
            <p className="mt-3 text-sm text-ink-400">Accept GitHub's collaborator invite first. Every push is evaluated (up to 3 per challenge).</p>
          </>
        ) : (
          <p className="mt-2 text-sm text-ink-300">
            {repo ? repo.message : 'No repository yet. It appears here a few moments after the challenge is created, if your GitHub username is set.'}
          </p>
        )}
      </Card>

      <Card className="p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-ink-400">Your submissions</h2>
        {submissions.length === 0 && <p className="mt-2 text-sm text-ink-300">Nothing pushed yet.</p>}
        <ul className="mt-2 space-y-3">
          {submissions.map((s) => (
            <li key={s.id} className="text-sm">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-ink-300">{s.commit_hash.slice(0, 7)}</span>
                {s.status === 'completed'
                  ? <span className="font-mono text-copper-300">{s.score} / 100</span>
                  : <StatusBadge status={s.status} />}
              </div>
              <p className="text-xs text-ink-400">{formatDate(s.created_at)}</p>
            </li>
          ))}
        </ul>
        {submissions.length > 0 && <Link to="/submissions" className="mt-3 inline-block text-sm text-copper-300 hover:underline">See feedback</Link>}
      </Card>
    </aside>
  );
}

const TABS = ['Problem', 'Build plan', 'Test cases'];

export default function ChallengePage() {
  const { challengeId } = useParams();
  const [tab, setTab] = useState('Problem');

  const { data, error, loading, reload } = useAsync(async () => {
    const [challenge, testcases, notifications, submissions] = await Promise.all([
      api.getChallenge(challengeId),
      api.getTestcases(challengeId).then((r) => r.testcases).catch(() => null),
      api.getNotifications().catch(() => []),
      api.getMySubmissions().catch(() => []),
    ]);
    return {
      challenge,
      testcases,
      repo: notifications.find((n) => n.challenge_id === challengeId) || null,
      submissions: submissions.filter((s) => s.challenge_id === challengeId),
    };
  }, [challengeId]);

  if (loading) return <PageLoader />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const { challenge, testcases, repo, submissions } = data;

  return (
    <div>
      <Link to={`/groups/${challenge.group_id}`} className="mb-4 inline-flex items-center gap-1.5 text-sm text-ink-300 hover:text-cream">
        <ArrowLeftIcon className="w-4 h-4" />Back to group
      </Link>
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <h1 className="text-3xl font-bold">{challenge.Topic}</h1>
        <DifficultyBadge difficulty={challenge.difficulty} />
      </div>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="min-w-0">
          <div className="mb-5 flex gap-1 border-b border-ink-800" role="tablist">
            {TABS.map((name) => (
              <button key={name} role="tab" aria-selected={tab === name} onClick={() => setTab(name)}
                className={`-mb-px border-b-2 px-4 py-2.5 text-sm ${tab === name ? 'border-copper-400 text-cream' : 'border-transparent text-ink-400 hover:text-cream'}`}>
                {name}
              </button>
            ))}
          </div>
          <Card className="p-4 sm:p-6">
            {tab === 'Problem' && (
              <div className="markdown"><Markdown>{challenge.problem_statement || '*No problem statement.*'}</Markdown></div>
            )}
            {tab === 'Build plan' && (
              <div className="markdown"><Markdown>{challenge.breakdown || '*No build plan was stored for this challenge.*'}</Markdown></div>
            )}
            {tab === 'Test cases' && (
              testcases ? <TestCases testcases={testcases} /> : <p className="text-ink-400">No test cases were stored for this challenge.</p>
            )}
          </Card>
        </div>
        <Sidebar challenge={challenge} repo={repo} submissions={submissions} />
      </div>
    </div>
  );
}
