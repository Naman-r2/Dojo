import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import api from '../api';
import { useAuth } from '../auth';
import { BellIcon, CopyButton, formatDate } from './ui';

const NOTIFICATION_POLL_MS = 30_000;

function NotificationBell() {
  const [items, setItems] = useState([]);
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    let cancelled = false;
    const load = () => api.getNotifications().then((list) => !cancelled && setItems(list)).catch(() => {});
    load();
    const id = setInterval(load, NOTIFICATION_POLL_MS);
    return () => { cancelled = true; clearInterval(id); };
  }, []);

  useEffect(() => {
    if (!open) return undefined;
    const onClick = (e) => {
      if (!ref.current?.contains(e.target)) {
        setOpen(false);
        setItems((list) => list.map((n) => ({ ...n, read: true })));
      }
    };
    document.addEventListener('mousedown', onClick);
    return () => document.removeEventListener('mousedown', onClick);
  }, [open]);

  const unread = items.filter((n) => !n.read).length;

  // Opening marks everything read on the server; the items stay highlighted
  // until the dropdown closes, however it is closed.
  function close() {
    setOpen(false);
    setItems((list) => list.map((n) => ({ ...n, read: true })));
  }

  function toggle() {
    if (open) {
      close();
      return;
    }
    setOpen(true);
    if (unread > 0) api.markNotificationsRead().catch(() => {});
  }

  return (
    <div className="relative" ref={ref}>
      <button onClick={toggle} aria-label={`Notifications${unread ? `, ${unread} unread` : ''}`} aria-expanded={open}
        className="relative rounded-lg p-2 text-ink-300 hover:bg-ink-800 hover:text-cream">
        <BellIcon />
        {unread > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-4.5 min-w-4.5 items-center justify-center rounded-full bg-copper-500 px-1 text-[11px] font-bold text-ink-950">
            {unread}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 z-30 mt-2 max-h-[70vh] w-96 max-w-[calc(100vw-2rem)] overflow-y-auto rounded-xl border border-ink-700 bg-ink-900 shadow-2xl">
          <p className="border-b border-ink-700 px-4 py-3 font-semibold">Notifications</p>
          {items.length === 0 && <p className="px-4 py-8 text-center text-sm text-ink-400">Nothing yet. New challenges show up here.</p>}
          {items.map((n) => (
            <div key={n.id} className={`border-b border-ink-800 px-4 py-3 last:border-0 ${n.read ? '' : 'bg-copper-500/5'}`}>
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-medium">{n.title}</p>
                {!n.read && <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-copper-400" aria-label="unread" />}
              </div>
              <p className="mt-1 text-sm text-ink-300">{n.message}</p>
              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="text-xs text-ink-400">{formatDate(n.created_at)}</span>
                {n.challenge_id && (
                  <Link to={`/challenges/${n.challenge_id}`} onClick={close} className="text-xs text-copper-300 hover:underline">
                    Open challenge
                  </Link>
                )}
                {n.clone_url && <CopyButton text={`git clone ${n.clone_url}`} label="Copy clone command" />}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const navClass = ({ isActive }) =>
  `whitespace-nowrap rounded-lg px-2.5 py-2 text-sm sm:px-3 ${isActive ? 'bg-ink-800 text-cream' : 'text-ink-300 hover:text-cream'}`;

export default function Layout() {
  const { user, logout } = useAuth();
  return (
    <>
      <header className="sticky top-0 z-20 border-b border-ink-800 bg-ink-950/85 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-1 px-3 sm:gap-2 sm:px-4">
          <Link to="/" className="mr-1 flex shrink-0 items-center gap-2.5 sm:mr-4" aria-label="DevDojo home">
            <img src="/logo.jpg" alt="" className="h-9 w-9 rounded-lg object-cover" />
            <span className="hidden text-lg font-bold tracking-tight sm:inline">Dev<span className="text-copper-400">Dojo</span></span>
          </Link>
          <nav className="flex items-center gap-1">
            <NavLink to="/" end className={navClass}>Groups</NavLink>
            <NavLink to="/submissions" className={navClass}>Submissions</NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-1">
            <NotificationBell />
            <NavLink to="/profile" className={navClass}><span className="inline-block max-w-24 truncate align-bottom">{user.username}</span></NavLink>
            <button onClick={logout} className="hidden whitespace-nowrap rounded-lg px-3 py-2 text-sm text-ink-300 hover:text-cream sm:block">Sign out</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        {!user.github_username && (
          <div className="mb-6 rounded-lg border border-copper-500/40 bg-copper-500/10 px-4 py-3 text-sm">
            Add your GitHub username on your <Link to="/profile" className="font-semibold text-copper-300 underline">profile</Link> so
            DevDojo can create your challenge repositories.
          </div>
        )}
        <Outlet />
      </main>
    </>
  );
}
