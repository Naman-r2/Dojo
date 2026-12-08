import { createContext, useCallback, useContext, useEffect, useState } from 'react';

// ---------- Icons ----------
const Icon = ({ className = 'w-5 h-5', children }) => (
  <svg className={className} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
);
export const UsersIcon = (p) => (
  <Icon {...p}>
    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" />
    <path d="M22 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />
  </Icon>
);
export const PlusIcon = (p) => <Icon {...p}><path d="M12 5v14M5 12h14" /></Icon>;
export const BellIcon = (p) => (
  <Icon {...p}><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.73 21a2 2 0 0 1-3.46 0" /></Icon>
);
export const ArrowLeftIcon = (p) => <Icon {...p}><path d="M19 12H5M12 19l-7-7 7-7" /></Icon>;
export const ClockIcon = (p) => <Icon {...p}><circle cx="12" cy="12" r="10" /><path d="M12 6v6l4 2" /></Icon>;
export const CopyIcon = (p) => (
  <Icon {...p}><rect x="9" y="9" width="13" height="13" rx="2" /><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" /></Icon>
);
export const TrophyIcon = (p) => (
  <Icon {...p}>
    <path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4z" /><path d="M17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3" />
  </Icon>
);
export const Spinner = ({ className = 'w-5 h-5' }) => (
  <svg className={`${className} animate-spin`} viewBox="0 0 24 24" fill="none" aria-hidden="true">
    <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" opacity="0.25" />
    <path d="M22 12a10 10 0 0 0-10-10" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
  </svg>
);

// ---------- Form controls ----------
const BUTTON_VARIANTS = {
  primary: 'bg-copper-500 text-ink-950 hover:bg-copper-400 font-semibold',
  secondary: 'bg-ink-700 text-cream hover:bg-ink-600',
  ghost: 'text-ink-300 hover:text-cream hover:bg-ink-800',
  danger: 'bg-red-500/15 text-red-300 hover:bg-red-500/25',
};

export function Button({ variant = 'primary', loading, disabled, className = '', children, type = 'button', ...props }) {
  return (
    <button type={type} disabled={disabled || loading} {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm transition-colors disabled:opacity-50 ${BUTTON_VARIANTS[variant]} ${className}`}>
      {loading && <Spinner className="w-4 h-4" />}
      {children}
    </button>
  );
}

export function Field({ id, label, hint, error, as: Tag = 'input', className = '', ...props }) {
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-ink-300 mb-1.5">{label}</label>
      <Tag id={id} aria-invalid={!!error} {...props}
        className={`w-full rounded-lg bg-ink-900 border px-3.5 py-2.5 text-cream placeholder-ink-400 disabled:opacity-60 focus:outline-none focus:ring-2 ${error ? 'border-red-400 focus:ring-red-400' : 'border-ink-700 focus:ring-copper-500'} ${className}`} />
      {error ? <p className="mt-1.5 text-sm text-red-300">{error}</p>
        : hint && <p className="mt-1.5 text-sm text-ink-400">{hint}</p>}
    </div>
  );
}

// ---------- Layout pieces ----------
export const Card = ({ className = '', children, ...props }) => (
  <div className={`rounded-xl border border-ink-700 bg-ink-900/80 ${className}`} {...props}>{children}</div>
);

export const PageLoader = () => (
  <div className="flex justify-center py-24 text-copper-400"><Spinner className="w-9 h-9" /></div>
);

export const ErrorBox = ({ message, onRetry }) => (
  <div role="alert" className="rounded-lg border border-red-400/30 bg-red-500/10 px-4 py-3 text-red-200">
    <p>{message}</p>
    {onRetry && <button onClick={onRetry} className="mt-1 text-sm text-copper-300 hover:underline">Try again</button>}
  </div>
);

export const EmptyState = ({ title, children }) => (
  <div className="rounded-xl border border-dashed border-ink-700 px-6 py-10 text-center">
    <p className="font-medium text-cream">{title}</p>
    {children && <p className="mt-1 text-sm text-ink-400">{children}</p>}
  </div>
);

export function Modal({ title, onClose, wide, children }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/70 p-4" onMouseDown={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} onMouseDown={(e) => e.stopPropagation()}
        className={`flex max-h-[85vh] w-full flex-col rounded-xl border border-ink-700 bg-ink-900 shadow-2xl ${wide ? 'max-w-2xl' : 'max-w-md'}`}>
        <div className="flex items-center justify-between border-b border-ink-700 px-6 py-4">
          <h2 className="text-lg font-semibold">{title}</h2>
          <button onClick={onClose} aria-label="Close" className="text-2xl leading-none text-ink-400 hover:text-cream">&times;</button>
        </div>
        <div className="overflow-y-auto p-6">{children}</div>
      </div>
    </div>
  );
}

// ---------- Small display helpers ----------
const DIFFICULTY = {
  Easy: 'bg-emerald-400/15 text-emerald-300',
  Medium: 'bg-amber-400/15 text-amber-300',
  Hard: 'bg-red-400/15 text-red-300',
};
export function DifficultyBadge({ difficulty }) {
  // Challenges stored by the old app use lower-case values.
  const label = difficulty ? difficulty[0].toUpperCase() + difficulty.slice(1).toLowerCase() : 'Unknown';
  return (
    <span className={`rounded px-2 py-0.5 text-xs font-semibold ${DIFFICULTY[label] || 'bg-ink-700 text-ink-300'}`}>{label}</span>
  );
}

const STATUS = {
  completed: 'bg-emerald-400/15 text-emerald-300',
  pending: 'bg-amber-400/15 text-amber-300',
  error: 'bg-red-400/15 text-red-300',
};
export const StatusBadge = ({ status }) => (
  <span className={`rounded px-2 py-0.5 text-xs font-semibold capitalize ${STATUS[status] || 'bg-ink-700 text-ink-300'}`}>
    {status === 'pending' ? 'Evaluating' : status}
  </span>
);

export const formatDate = (value) =>
  value ? new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '—';

export function CopyButton({ text, label = 'Copy' }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }
  return (
    <button onClick={copy} className="inline-flex items-center gap-1.5 rounded px-2 py-1 text-xs text-copper-300 hover:bg-ink-800">
      <CopyIcon className="w-3.5 h-3.5" />{copied ? 'Copied' : label}
    </button>
  );
}

// ---------- Toasts ----------
const ToastContext = createContext(() => {});
export const useToast = () => useContext(ToastContext);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const toast = useCallback((message, kind = 'success') => {
    const id = crypto.randomUUID();
    setToasts((list) => [...list, { id, message, kind }]);
    setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), 4000);
  }, []);

  return (
    <ToastContext.Provider value={toast}>
      {children}
      <div className="fixed bottom-5 left-1/2 z-50 flex -translate-x-1/2 flex-col gap-2" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id}
            className={`rounded-lg border px-4 py-2.5 text-sm shadow-lg ${t.kind === 'error' ? 'border-red-400/40 bg-red-950 text-red-100' : 'border-ink-600 bg-ink-800 text-cream'}`}>
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
