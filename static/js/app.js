import { apiRequest, showStatus } from './api.js';

const passwordToggles = document.querySelectorAll('.password-toggle');
passwordToggles.forEach((toggleButton) => {
  toggleButton.addEventListener('click', () => {
    const input = toggleButton.closest('.password-wrap')?.querySelector('input');
    if (!input) return;

    const visible = input.type === 'text';
    input.type = visible ? 'password' : 'text';
    toggleButton.textContent = visible ? 'Show' : 'Hide';
    toggleButton.setAttribute('aria-label', visible ? 'Show password' : 'Hide password');
  });
});

const formPayload = (form) => Object.fromEntries(new FormData(form).entries());
const submitForm = (selector, endpoint, prepare = (data) => data) => {
  document.querySelector(selector)?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      await apiRequest(endpoint, {
        method: 'POST',
        body: JSON.stringify(prepare(formPayload(form)))
      });
      window.location.reload();
    } catch (error) {
      showStatus(error.message, 'error');
    }
  });
};

submitForm('[data-create-student]', '/api/students', (data) => ({
  ...data,
  study_year: Number(data.study_year),
  gpa: data.gpa ? Number(data.gpa) : null
}));
submitForm('[data-create-user]', '/api/users');
submitForm('[data-create-intervention]', '/api/interventions');
submitForm('[data-create-record]', '/api/academic-records', (data) => ({
  ...data,
  gpa: Number(data.gpa),
  credits_earned: Number(data.credits_earned),
  failed_courses: Number(data.failed_courses),
  attendance_rate: Number(data.attendance_rate)
}));

document.querySelector('[data-create-prediction]')?.addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = formPayload(event.currentTarget);
  const studentId = data.student_id;
  const features = Object.fromEntries(
    Object.entries(data)
      .filter(([key]) => key.startsWith('feature__'))
      .map(([key, value]) => [key.slice('feature__'.length), Number(value)])
  );
  try {
    await apiRequest('/api/predictions', {
      method: 'POST',
      body: JSON.stringify({ student_id: studentId, features })
    });
    window.location.reload();
  } catch (error) {
    showStatus(error.message, 'error');
  }
});

document.querySelector('[data-risk-threshold]')?.addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = formPayload(event.currentTarget);
  try {
    await apiRequest('/api/settings/risk-threshold', {
      method: 'PUT',
      body: JSON.stringify({ moderate_threshold: Number(data.moderate_threshold) })
    });
    showStatus('Risk threshold saved.');
  } catch (error) {
    showStatus(error.message, 'error');
  }
});

document.querySelectorAll('[data-alert-status]').forEach((select) => {
  select.addEventListener('change', async () => {
    try {
      await apiRequest(`/api/alerts/${select.dataset.alertStatus}`, {
        method: 'PATCH',
        body: JSON.stringify({ review_status: select.value })
      });
      showStatus('Alert status updated.');
    } catch (error) {
      showStatus(error.message, 'error');
    }
  });
});

document.querySelectorAll('[data-toggle-user]').forEach((button) => {
  button.addEventListener('click', async () => {
    const activate = button.dataset.active !== 'true';
    try {
      await apiRequest(`/api/users/${button.dataset.toggleUser}`, {
        method: 'PATCH',
        body: JSON.stringify({ is_active: activate })
      });
      window.location.reload();
    } catch (error) {
      showStatus(error.message, 'error');
    }
  });
});

document.querySelectorAll('[data-user-role]').forEach((select) => {
  select.addEventListener('change', async () => {
    try {
      await apiRequest(`/api/users/${select.dataset.userRole}`, {
        method: 'PATCH',
        body: JSON.stringify({ role: select.value })
      });
      showStatus('User role updated.');
    } catch (error) {
      showStatus(error.message, 'error');
    }
  });
});

document.querySelector('[data-change-password]')?.addEventListener('submit', async (event) => {
  event.preventDefault();
  try {
    await apiRequest('/api/profile/password', {
      method: 'POST',
      body: JSON.stringify(formPayload(event.currentTarget))
    });
    event.currentTarget.reset();
    showStatus('Password changed.');
  } catch (error) {
    showStatus(error.message, 'error');
  }
});

document.querySelectorAll('[data-intervention-status]').forEach((select) => {
  select.addEventListener('change', async () => {
    try {
      await apiRequest(`/api/interventions/${select.dataset.interventionStatus}`, {
        method: 'PUT',
        body: JSON.stringify({ status: select.value })
      });
      showStatus('Intervention status updated.');
    } catch (error) {
      showStatus(error.message, 'error');
    }
  });
});

document.querySelectorAll('[data-table-search]').forEach((input) => {
  const table = document.getElementById(input.dataset.tableSearch);
  input.addEventListener('input', () => {
    const query = input.value.trim().toLocaleLowerCase();
    table?.querySelectorAll('tbody tr').forEach((row) => {
      row.hidden = !row.textContent.toLocaleLowerCase().includes(query);
    });
  });
});

document.querySelector('[data-print-report]')?.addEventListener('click', () => window.print());
