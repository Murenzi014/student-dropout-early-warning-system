export async function apiRequest(url, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
  const headers = {
    'Content-Type': 'application/json',
    ...(csrfToken && !['GET', 'HEAD', 'OPTIONS'].includes(method) ? { 'X-CSRFToken': csrfToken } : {}),
    ...(options.headers || {})
  };

  const response = await fetch(url, {
    credentials: 'same-origin',
    ...options,
    headers
  });

  if (response.status === 401) {
    window.location.href = '/login';
    throw new Error('Session expired. Please sign in again.');
  }

  const payload = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(payload.error || 'Request failed');
  }

  return payload;
}

export function showStatus(message, type = 'info') {
  const existing = document.querySelector('#status-toast');
  if (existing) existing.remove();

  const el = document.createElement('div');
  el.id = 'status-toast';
  el.className = `fixed right-6 top-6 z-50 rounded-xl border px-4 py-3 text-sm shadow-lg ${
    type === 'error' ? 'border-red-200 bg-red-50 text-red-700' : 'border-blue-200 bg-blue-50 text-blue-700'
  }`;
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 3000);
}
