import { useState } from 'react';
import api from '../api';
import { useAuth } from '../auth';
import { Button, Card, Field, useToast } from '../components/ui';

const GITHUB_USERNAME = /^[A-Za-z0-9-]{1,39}$/;

export default function ProfilePage() {
  const { user, setUser, logout } = useAuth();
  const toast = useToast();
  const [github, setGithub] = useState(user.github_username || '');
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  async function submit(e) {
    e.preventDefault();
    const value = github.trim().replace(/^@/, '');
    if (!GITHUB_USERNAME.test(value)) {
      setError('Enter your GitHub username (letters, numbers and hyphens).');
      return;
    }
    setError(null);
    setSaving(true);
    try {
      setUser(await api.updateMe(value));
      setGithub(value);
      toast('Profile saved.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-xl">
      <h1 className="text-3xl font-bold">Profile</h1>
      <p className="mb-6 mt-1 text-ink-300">Your GitHub username is how DevDojo invites you to challenge repositories.</p>
      <Card className="p-6">
        <form onSubmit={submit} className="space-y-4" noValidate>
          <Field id="username" label="Username" value={user.username} disabled readOnly />
          <Field id="email" label="Email" value={user.email} disabled readOnly />
          <Field id="github" label="GitHub username" value={github} onChange={(e) => setGithub(e.target.value)} error={error}
            placeholder="octocat" hint="Used for repository invitations on new challenges." autoComplete="off" />
          <Button type="submit" loading={saving} disabled={github.trim() === (user.github_username || '')}>Save changes</Button>
        </form>
      </Card>
      <Button variant="secondary" onClick={logout} className="mt-6">Sign out</Button>
    </div>
  );
}
