const API_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const TOKEN_KEY = 'dojo_token';

export const session = {
  getToken: () => localStorage.getItem(TOKEN_KEY),
  setToken: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
  // AuthProvider registers a handler so an expired token sends the user back to login.
  onExpired: () => {},
};

function errorMessage(data, fallback) {
  const detail = data?.detail;
  if (typeof detail === 'string') return detail;
  // FastAPI validation errors: [{ loc, msg }, ...]
  if (Array.isArray(detail)) return detail.map((d) => `${d.loc?.at(-1) ?? 'field'}: ${d.msg}`).join('; ');
  return fallback;
}

async function send(path, options) {
  try {
    return await fetch(`${API_URL}${path}`, options);
  } catch {
    throw new Error(`Cannot reach the DevDojo backend at ${API_URL}. Is it running?`);
  }
}

async function request(path, { method = 'GET', body } = {}) {
  const token = session.getToken();
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await send(path, { method, headers, body: body ? JSON.stringify(body) : undefined });

  if (response.status === 401 && token) {
    session.clear();
    session.onExpired();
    throw new Error('Your session has expired. Please sign in again.');
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(errorMessage(data, `Request failed (${response.status})`));
  }
  return response.status === 204 ? null : response.json();
}

const api = {
  async login(email, password) {
    const response = await send('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ username: email, password }),
    });
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(errorMessage(data, 'Login failed'));
    session.setToken(data.access_token);
  },
  register: (username, email, password) =>
    request('/auth/register', { method: 'POST', body: { username, email, password } }),
  getMe: () => request('/auth/me'),
  updateMe: (github_username) => request('/auth/me', { method: 'PUT', body: { github_username } }),

  getGroups: () => request('/groups/'),
  getGroup: (id) => request(`/groups/${id}`),
  getGroupMembers: (id) => request(`/groups/${id}/members`),
  createGroup: (name, description) => request('/groups/', { method: 'POST', body: { name, description } }),
  joinGroup: (id) => request(`/groups/${id}/join`, { method: 'POST' }),
  deleteGroup: (id) => request(`/groups/${id}`, { method: 'DELETE' }),

  getGroupLeaderboard: (id) => request(`/leaderboard/group/${id}`),
  getGlobalLeaderboard: () => request('/leaderboard/global'),

  createChallenge: (group_id, Topic, difficulty) =>
    request('/challenges/', { method: 'POST', body: { group_id, Topic, difficulty } }),
  getGroupChallenges: (groupId) => request(`/challenges/group/${groupId}/previous`),
  getChallenge: (id) => request(`/challenges/${id}`),
  getTestcases: (challengeId) => request(`/testcases/${challengeId}`),
  getFeedback: (userId) => request(`/challenges/feedback/${userId}`),

  getMySubmissions: () => request('/submissions/'),

  getNotifications: () => request('/notifications/'),
  markNotificationsRead: () => request('/notifications/read-all', { method: 'POST' }),
};

export default api;
