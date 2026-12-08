import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../api';
import { useAuth } from '../auth';
import { Button, ErrorBox, Field, useToast } from '../components/ui';

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function validate({ username, email, password }) {
  const errors = {};
  if (username !== undefined && username.trim().length < 3) errors.username = 'At least 3 characters';
  if (!EMAIL_PATTERN.test(email)) errors.email = 'Enter a valid email address';
  if (password.length < 4) errors.password = 'At least 4 characters';
  return errors;
}

const STEPS = [
  ['Pick a topic', 'An AI pipeline writes the problem, a build plan and the test cases.'],
  ['Get your repo', 'Every member receives a private GitHub repository for the challenge.'],
  ['Push to submit', 'Each push is graded against the test cases and scored on the leaderboard.'],
];

function AuthLayout({ title, subtitle, children }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <aside className="hidden flex-col justify-between border-r border-ink-800 bg-ink-900 p-12 lg:flex">
        <div className="flex items-center gap-3">
          <img src="/logo.jpg" alt="" className="h-11 w-11 rounded-xl object-cover" />
          <span className="text-xl font-bold tracking-tight">Dev<span className="text-copper-400">Dojo</span></span>
        </div>
        <div>
          <h2 className="max-w-md text-4xl font-bold leading-tight">Train together. <span className="text-copper-400">Ship</span> to score.</h2>
          <ol className="mt-10 space-y-6">
            {STEPS.map(([name, text], i) => (
              <li key={name} className="flex gap-4">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-copper-500/50 font-mono text-sm text-copper-300">{i + 1}</span>
                <div>
                  <p className="font-semibold">{name}</p>
                  <p className="text-sm text-ink-300">{text}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
        <p className="text-sm text-ink-400">AI-generated coding challenges for groups.</p>
      </aside>
      <main className="flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <img src="/logo.jpg" alt="DevDojo" className="mb-6 h-14 w-14 rounded-xl object-cover lg:hidden" />
          <h1 className="text-3xl font-bold">{title}</h1>
          <p className="mb-8 mt-2 text-ink-300">{subtitle}</p>
          {children}
        </div>
      </main>
    </div>
  );
}

export function LoginPage() {
  const { login } = useAuth();
  const [form, setForm] = useState({ email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    const found = validate(form);
    setErrors(found);
    setError(null);
    if (Object.keys(found).length) return;
    setLoading(true);
    try {
      await login(form.email, form.password);
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  }

  return (
    <AuthLayout title="Welcome back" subtitle="Sign in to continue your training.">
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <ErrorBox message={error} />}
        <Field id="email" label="Email" type="email" autoComplete="email" value={form.email} onChange={set('email')} error={errors.email} />
        <Field id="password" label="Password" type="password" autoComplete="current-password" value={form.password} onChange={set('password')} error={errors.password} />
        <Button type="submit" loading={loading} className="w-full">Sign in</Button>
      </form>
      <p className="mt-6 text-sm text-ink-300">
        New here? <Link to="/register" className="font-semibold text-copper-300 hover:underline">Create an account</Link>
      </p>
    </AuthLayout>
  );
}

export function RegisterPage() {
  const navigate = useNavigate();
  const toast = useToast();
  const [form, setForm] = useState({ username: '', email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    const found = validate(form);
    setErrors(found);
    setError(null);
    if (Object.keys(found).length) return;
    setLoading(true);
    try {
      await api.register(form.username.trim(), form.email, form.password);
      toast('Account created. Sign in to get started.');
      navigate('/');
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  }

  return (
    <AuthLayout title="Join the dojo" subtitle="Create your account to start competing.">
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <ErrorBox message={error} />}
        <Field id="username" label="Username" autoComplete="username" value={form.username} onChange={set('username')} error={errors.username} />
        <Field id="email" label="Email" type="email" autoComplete="email" value={form.email} onChange={set('email')} error={errors.email} />
        <Field id="password" label="Password" type="password" autoComplete="new-password" value={form.password} onChange={set('password')} error={errors.password} />
        <Button type="submit" loading={loading} className="w-full">Create account</Button>
      </form>
      <p className="mt-6 text-sm text-ink-300">
        Already registered? <Link to="/" className="font-semibold text-copper-300 hover:underline">Sign in</Link>
      </p>
    </AuthLayout>
  );
}
