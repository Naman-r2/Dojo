import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import api from '../api';
import { useAuth } from '../auth';
import { useAsync } from '../hooks';
import {
  ArrowLeftIcon, Button, Card, DifficultyBadge, EmptyState, ErrorBox, Field, Modal, PageLoader, PlusIcon,
  Spinner, formatDate, useToast,
} from '../components/ui';

const DIFFICULTIES = ['Easy', 'Medium', 'Hard'];

function CreateChallengeModal({ groupId, onClose, onCreated }) {
  const [topic, setTopic] = useState('');
  const [difficulty, setDifficulty] = useState('Easy');
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (topic.trim().length < 3) {
      setError('Describe the topic in at least 3 characters.');
      return;
    }
    setError(null);
    setLoading(true);
    try {
      onCreated(await api.createChallenge(groupId, topic.trim(), difficulty));
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  }

  return (
    <Modal title="New challenge" onClose={loading ? () => {} : onClose}>
      {loading ? (
        <div className="py-8 text-center">
          <Spinner className="mx-auto h-9 w-9 text-copper-400" />
          <p className="mt-4 font-medium">Generating the challenge…</p>
          <p className="mt-1 text-sm text-ink-300">Writing the problem statement, the build plan and the test cases. This usually takes under a minute.</p>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          {error && <ErrorBox message={error} />}
          <Field id="topic" label="Topic" value={topic} onChange={(e) => setTopic(e.target.value)} maxLength={200} autoFocus
            placeholder="e.g. REST API for a todo list with JWT auth" />
          <fieldset>
            <legend className="mb-1.5 block text-sm font-medium text-ink-300">Difficulty</legend>
            <div className="grid grid-cols-3 gap-2">
              {DIFFICULTIES.map((d) => (
                <label key={d}
                  className={`cursor-pointer rounded-lg border px-3 py-2 text-center text-sm ${difficulty === d ? 'border-copper-500 bg-copper-500/10 text-cream' : 'border-ink-700 text-ink-300 hover:border-ink-600'}`}>
                  <input type="radio" name="difficulty" value={d} checked={difficulty === d} onChange={() => setDifficulty(d)} className="sr-only" />
                  {d}
                </label>
              ))}
            </div>
          </fieldset>
          <p className="text-sm text-ink-400">Every member gets a private GitHub repo and 8 hours to push a solution.</p>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={onClose}>Cancel</Button>
            <Button type="submit">Generate challenge</Button>
          </div>
        </form>
      )}
    </Modal>
  );
}

function FeedbackModal({ entry, onClose }) {
  const { data, error, loading } = useAsync(() => api.getFeedback(entry.user_id), [entry.user_id]);
  return (
    <Modal title={`Recent feedback for ${entry.username}`} onClose={onClose} wide>
      {loading && <p className="text-ink-400">Loading…</p>}
      {error && <ErrorBox message={error} />}
      {data && data.length === 0 && <p className="text-ink-400">No evaluated submissions yet.</p>}
      <div className="space-y-4">
        {data && data.map((item) => (
          <div key={`${item.challenge_id}-${item.processed_at}`} className="rounded-lg border border-ink-700 p-4">
            <div className="flex items-center justify-between gap-3">
              <span className="font-mono text-lg text-copper-300">{item.score ?? 0}<span className="text-sm text-ink-400"> / 100</span></span>
              <span className="text-xs text-ink-400">{formatDate(item.processed_at)}</span>
            </div>
            <p className="mt-2 whitespace-pre-wrap text-sm text-ink-300">{item.feedback}</p>
            <Link to={`/challenges/${item.challenge_id}`} className="mt-2 inline-block text-xs text-copper-300 hover:underline">Open challenge</Link>
          </div>
        ))}
      </div>
    </Modal>
  );
}

function Leaderboard({ entries, onSelect }) {
  const { user } = useAuth();
  if (entries.length === 0) {
    return <EmptyState title="No scores yet">Scores appear here once a submission has been evaluated.</EmptyState>;
  }
  return (
    <Card className="overflow-hidden">
      <table className="w-full text-sm">
        <thead className="bg-ink-800 text-left text-xs uppercase tracking-wider text-ink-400">
          <tr><th className="px-4 py-3 w-16">Rank</th><th className="px-4 py-3">Member</th><th className="px-4 py-3 text-right">XP</th><th className="px-4 py-3" /></tr>
        </thead>
        <tbody>
          {entries.map((entry, i) => (
            <tr key={entry.user_id} className={`border-t border-ink-800 ${entry.user_id === user.id ? 'bg-copper-500/5' : ''}`}>
              <td className={`px-4 py-3 font-mono ${i < 3 ? 'text-copper-300' : 'text-ink-400'}`}>{i + 1}</td>
              <td className="px-4 py-3">{entry.username}{entry.user_id === user.id && <span className="ml-2 text-xs text-ink-400">you</span>}</td>
              <td className="px-4 py-3 text-right font-mono">{Math.round(entry.xp)}</td>
              <td className="px-4 py-3 text-right">
                <button onClick={() => onSelect(entry)} className="text-copper-300 hover:underline">Feedback</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function ChallengeList({ challenges }) {
  if (challenges.length === 0) {
    return <EmptyState title="No challenges yet">Create the first one to get this group started.</EmptyState>;
  }
  return (
    <div className="space-y-3">
      {challenges.map((c) => {
        const live = c.deadline && new Date(c.deadline) > new Date();
        return (
          <Link key={c.id} to={`/challenges/${c.id}`} className="block">
            <Card className="flex items-center gap-4 p-4 transition-colors hover:border-copper-500/60">
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{c.Topic}</p>
                <p className="mt-0.5 text-xs text-ink-400">{c.created_at ? `Created ${formatDate(c.created_at)}` : 'Earlier challenge'}</p>
              </div>
              {live && <span className="rounded bg-copper-500/15 px-2 py-0.5 text-xs font-semibold text-copper-300">Live</span>}
              <DifficultyBadge difficulty={c.difficulty} />
            </Card>
          </Link>
        );
      })}
    </div>
  );
}

const TABS = ['Challenges', 'Leaderboard', 'Members'];

export default function GroupPage() {
  const { groupId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [tab, setTab] = useState('Challenges');
  const [creating, setCreating] = useState(false);
  const [feedbackFor, setFeedbackFor] = useState(null);
  const [joining, setJoining] = useState(false);

  const { data, error, loading, reload, setData } = useAsync(async () => {
    const [group, challenges, leaderboard, members] = await Promise.all([
      api.getGroup(groupId),
      api.getGroupChallenges(groupId),
      api.getGroupLeaderboard(groupId),
      api.getGroupMembers(groupId),
    ]);
    return { group, challenges, leaderboard, members };
  }, [groupId]);

  if (loading) return <PageLoader />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;

  const { group, challenges, leaderboard, members } = data;
  const isMember = group.members.includes(user.id);

  async function join() {
    setJoining(true);
    try {
      await api.joinGroup(groupId);
      toast(`You joined ${group.name}.`);
      reload();
    } catch (err) {
      toast(err.message, 'error');
    } finally {
      setJoining(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Delete the group "${group.name}"? This cannot be undone.`)) return;
    try {
      await api.deleteGroup(groupId);
      toast('Group deleted.');
      navigate('/');
    } catch (err) {
      toast(err.message, 'error');
    }
  }

  function onChallengeCreated(challenge) {
    setData((d) => ({ ...d, challenges: [challenge, ...d.challenges] }));
    setCreating(false);
    toast('Challenge created. Repositories are being set up.');
    navigate(`/challenges/${challenge.id}`);
  }

  return (
    <div>
      <Link to="/" className="mb-4 inline-flex items-center gap-1.5 text-sm text-ink-300 hover:text-cream">
        <ArrowLeftIcon className="w-4 h-4" />All groups
      </Link>

      <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-3xl font-bold">{group.name}</h1>
          <p className="mt-1 max-w-2xl text-ink-300">{group.description}</p>
        </div>
        <div className="flex gap-2">
          {isMember
            ? <Button onClick={() => setCreating(true)}><PlusIcon className="w-4 h-4" />New challenge</Button>
            : <Button loading={joining} onClick={join}>Join group</Button>}
          {group.created_by === user.id && <Button variant="danger" onClick={remove}>Delete</Button>}
        </div>
      </div>

      <div className="mb-6 flex gap-1 border-b border-ink-800" role="tablist">
        {TABS.map((name) => (
          <button key={name} role="tab" aria-selected={tab === name} onClick={() => setTab(name)}
            className={`-mb-px border-b-2 px-4 py-2.5 text-sm ${tab === name ? 'border-copper-400 text-cream' : 'border-transparent text-ink-400 hover:text-cream'}`}>
            {name}
            <span className="ml-2 text-xs text-ink-400">
              {{ Challenges: challenges.length, Leaderboard: leaderboard.length, Members: members.length }[name]}
            </span>
          </button>
        ))}
      </div>

      {tab === 'Challenges' && <ChallengeList challenges={challenges} />}
      {tab === 'Leaderboard' && <Leaderboard entries={leaderboard} onSelect={setFeedbackFor} />}
      {tab === 'Members' && (
        <Card className="divide-y divide-ink-800">
          {members.map((m) => (
            <div key={m.id} className="flex items-center justify-between px-4 py-3 text-sm">
              <span>{m.username}{m.id === group.created_by && <span className="ml-2 text-xs text-copper-300">owner</span>}</span>
              <span className="font-mono text-ink-400">{m.github_username ? `@${m.github_username}` : 'no GitHub username'}</span>
            </div>
          ))}
        </Card>
      )}

      {creating && <CreateChallengeModal groupId={groupId} onClose={() => setCreating(false)} onCreated={onChallengeCreated} />}
      {feedbackFor && <FeedbackModal entry={feedbackFor} onClose={() => setFeedbackFor(null)} />}
    </div>
  );
}
