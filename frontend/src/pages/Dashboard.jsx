import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../api';
import { useAuth } from '../auth';
import { useAsync } from '../hooks';
import {
  Button, Card, EmptyState, ErrorBox, Field, Modal, PageLoader, PlusIcon, TrophyIcon, UsersIcon, useToast,
} from '../components/ui';

function CreateGroupModal({ onClose, onCreated }) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (name.trim().length < 2 || description.trim().length < 2) {
      setError('Give the group a name and a short description.');
      return;
    }
    setLoading(true);
    try {
      onCreated(await api.createGroup(name.trim(), description.trim()));
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  }

  return (
    <Modal title="Create a group" onClose={onClose}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <ErrorBox message={error} />}
        <Field id="group-name" label="Name" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} autoFocus />
        <Field id="group-description" label="Description" as="textarea" rows={3} value={description}
          onChange={(e) => setDescription(e.target.value)} maxLength={500} hint="What does this group practise?" />
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={loading}>Create group</Button>
        </div>
      </form>
    </Modal>
  );
}

function GroupCard({ group, joined, onJoin }) {
  const [joining, setJoining] = useState(false);
  async function join(e) {
    e.preventDefault(); // the card is a link
    setJoining(true);
    await onJoin(group);
    setJoining(false);
  }
  return (
    <Link to={`/groups/${group.id}`}>
      <Card className="flex h-full flex-col p-5 transition-colors hover:border-copper-500/60">
        <h3 className="font-semibold">{group.name}</h3>
        <p className="mt-1 line-clamp-2 flex-1 text-sm text-ink-300">{group.description}</p>
        <div className="mt-4 flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-sm text-ink-400">
            <UsersIcon className="w-4 h-4" />{group.members.length} {group.members.length === 1 ? 'member' : 'members'}
          </span>
          {!joined && <Button variant="secondary" loading={joining} onClick={join} className="px-3 py-1.5">Join</Button>}
        </div>
      </Card>
    </Link>
  );
}

function GlobalLeaderboard() {
  const { user } = useAuth();
  const { data, error, loading } = useAsync(() => api.getGlobalLeaderboard(), []);
  return (
    <Card className="p-5">
      <h2 className="flex items-center gap-2 font-semibold"><TrophyIcon className="w-5 h-5 text-copper-400" />Global leaderboard</h2>
      {loading && <p className="mt-4 text-sm text-ink-400">Loading…</p>}
      {error && <p className="mt-4 text-sm text-red-300">{error}</p>}
      {data && data.length === 0 && <p className="mt-4 text-sm text-ink-400">No scores yet. Be the first to submit.</p>}
      {data && data.length > 0 && (
        <ol className="mt-4 space-y-1">
          {data.slice(0, 10).map((entry, i) => (
            <li key={entry.user_id}
              className={`flex items-center gap-3 rounded-lg px-2 py-1.5 text-sm ${entry.user_id === user.id ? 'bg-copper-500/10' : ''}`}>
              <span className={`w-5 text-right font-mono ${i < 3 ? 'text-copper-300' : 'text-ink-400'}`}>{i + 1}</span>
              <span className="flex-1 truncate">{entry.username}</span>
              <span className="font-mono text-ink-300">{Math.round(entry.xp)} XP</span>
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const { data: groups, error, loading, reload, setData } = useAsync(() => api.getGroups(), []);
  const [creating, setCreating] = useState(false);

  async function join(group) {
    try {
      const updated = await api.joinGroup(group.id);
      setData((list) => list.map((g) => (g.id === updated.id ? updated : g)));
      toast(`You joined ${group.name}.`);
    } catch (err) {
      toast(err.message, 'error');
    }
  }

  const mine = (groups || []).filter((g) => g.members.includes(user.id));
  const others = (groups || []).filter((g) => !g.members.includes(user.id));

  return (
    <div className="grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div>
        <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold">Welcome, {user.username}</h1>
            <p className="mt-1 text-ink-300">Open a group to see its challenges, or start a new one.</p>
          </div>
          <Button onClick={() => setCreating(true)}><PlusIcon className="w-4 h-4" />New group</Button>
        </div>

        {loading && <PageLoader />}
        {error && <ErrorBox message={error} onRetry={reload} />}

        {groups && (
          <div className="space-y-10">
            <section>
              <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-ink-400">Your groups</h2>
              {mine.length === 0
                ? <EmptyState title="You are not in a group yet">Join one below or create your own.</EmptyState>
                : <div className="grid gap-4 sm:grid-cols-2">{mine.map((g) => <GroupCard key={g.id} group={g} joined />)}</div>}
            </section>
            {others.length > 0 && (
              <section>
                <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-ink-400">Discover</h2>
                <div className="grid gap-4 sm:grid-cols-2">{others.map((g) => <GroupCard key={g.id} group={g} onJoin={join} />)}</div>
              </section>
            )}
          </div>
        )}
      </div>

      <aside><GlobalLeaderboard /></aside>

      {creating && (
        <CreateGroupModal onClose={() => setCreating(false)} onCreated={(group) => navigate(`/groups/${group.id}`)} />
      )}
    </div>
  );
}
