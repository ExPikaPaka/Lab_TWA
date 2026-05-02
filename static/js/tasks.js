/* =========================================================
   tasks.js – task CRUD + rendering
   ========================================================= */

import { authHeaders, showAlert, hideAlert } from './utils.js';
import { logout } from './auth.js';

// ── Init ───────────────────────────────────────────────────

export function initDashboard() {
  loadTasks();
}

// ── Load tasks ─────────────────────────────────────────────

export async function loadTasks() {
  const filtru = document.getElementById('filtru-nefinalizate').checked;
  const url = '/sarcini' + (filtru ? '?doar_nefinalizate=true' : '');

  const resp = await fetch(url, { headers: authHeaders() });
  if (resp.status === 401) { logout(); return; }

  const sarcini = await resp.json();
  renderTasks(sarcini);
}

// ── Render tasks ───────────────────────────────────────────

function renderTasks(sarcini) {
  const container = document.getElementById('tasks-container');
  const countEl   = document.getElementById('tasks-count');
  container.innerHTML = '';

  countEl.textContent = sarcini.length + (sarcini.length === 1 ? ' sarcină' : ' sarcini');

  if (sarcini.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <i class="fa-regular fa-clipboard"></i>
        <p class="mb-0">Nu ai nicio sarcină. Adaugă una mai sus!</p>
      </div>`;
    return;
  }

  sarcini.forEach(s => container.appendChild(buildTaskCard(s)));
}

function buildTaskCard(s) {
  const done = !!s.finalizata;

  const card = document.createElement('div');
  card.className = 'task-card' + (done ? ' finalizata' : '');
  card.id = 'task-' + s.id;

  // ── View row ──────────────────────────────────────────
  const viewRow = document.createElement('div');
  viewRow.className = 'task-view';

  // Status dot
  const dot = document.createElement('span');
  dot.className = 'task-status-dot ' + (done ? 'done' : 'pending');
  viewRow.appendChild(dot);

  // Body text
  const body = document.createElement('div');
  body.className = 'task-body';

  const titleEl = document.createElement('p');
  titleEl.className = 'task-title' + (done ? ' done' : '');
  titleEl.textContent = s.titlu;
  body.appendChild(titleEl);

  if (s.descriere) {
    const descEl = document.createElement('p');
    descEl.className = 'task-desc';
    descEl.textContent = s.descriere;
    body.appendChild(descEl);
  }

  const badge = document.createElement('span');
  badge.className = 'task-badge ' + (done ? 'done' : 'pending');
  badge.textContent = done ? 'Finalizată' : 'În progres';
  body.appendChild(badge);

  viewRow.appendChild(body);

  // Actions
  const actions = document.createElement('div');
  actions.className = 'task-actions';

  if (!done) {
    const btnComplete = mkBtn('complete', '<i class="fa-solid fa-check"></i> Finalizează', () => completeTask(s.id));
    actions.appendChild(btnComplete);
  }

  actions.appendChild(mkBtn('edit',   '<i class="fa-solid fa-pen"></i> Editează', () => toggleEdit(s.id, true)));
  actions.appendChild(mkBtn('delete', '<i class="fa-solid fa-trash"></i> Șterge',  () => deleteTask(s.id)));

  viewRow.appendChild(actions);
  card.appendChild(viewRow);

  // ── Edit row ──────────────────────────────────────────
  const editRow = document.createElement('div');
  editRow.className = 'task-edit';
  editRow.id = 'edit-' + s.id;

  const inp = document.createElement('input');
  inp.type = 'text';
  inp.className = 'form-control';
  inp.id = 'edit-titlu-' + s.id;
  inp.value = s.titlu;
  inp.maxLength = 200;
  inp.placeholder = 'Titlu *';
  editRow.appendChild(inp);

  const ta = document.createElement('textarea');
  ta.className = 'form-control';
  ta.id = 'edit-descriere-' + s.id;
  ta.rows = 2;
  ta.maxLength = 1000;
  ta.value = s.descriere ?? '';
  ta.placeholder = 'Descriere (opțional)';
  editRow.appendChild(ta);

  const editActions = document.createElement('div');
  editActions.className = 'd-flex gap-2 mt-1';
  editActions.appendChild(mkBtn('save',   '<i class="fa-solid fa-floppy-disk"></i> Salvează', () => saveTask(s.id)));
  editActions.appendChild(mkBtn('cancel', '<i class="fa-solid fa-xmark"></i> Anulează',       () => toggleEdit(s.id, false)));
  editRow.appendChild(editActions);

  card.appendChild(editRow);
  return card;
}

function mkBtn(cls, html, onClick) {
  const btn = document.createElement('button');
  btn.className = 'btn-task ' + cls;
  btn.innerHTML = html;
  btn.addEventListener('click', onClick);
  return btn;
}

// ── Toggle edit row ────────────────────────────────────────

function toggleEdit(id, show) {
  document.getElementById('edit-' + id).style.display = show ? 'block' : 'none';
}

// ── Create task ────────────────────────────────────────────

export async function createTask() {
  const titlu    = document.getElementById('new-titlu').value.trim();
  const descriere = document.getElementById('new-descriere').value.trim();
  hideAlert('create-alert');

  if (!titlu) {
    showAlert('create-alert', 'Titlul este obligatoriu.');
    return;
  }

  const body = { titlu };
  if (descriere) body.descriere = descriere;

  const resp = await fetch('/sarcini', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(body)
  });

  if (resp.status === 401) { logout(); return; }

  if (resp.ok) {
    document.getElementById('new-titlu').value    = '';
    document.getElementById('new-descriere').value = '';
    loadTasks();
  } else {
    const data = await resp.json();
    const msg = data.detail;
    showAlert('create-alert', Array.isArray(msg) ? msg.map(e => e.msg).join(' ') : (msg ?? 'Eroare la creare.'));
  }
}

// ── Save (edit) task ───────────────────────────────────────

async function saveTask(id) {
  const titlu    = document.getElementById('edit-titlu-' + id).value.trim();
  const descriere = document.getElementById('edit-descriere-' + id).value.trim();

  const body = {};
  if (titlu) body.titlu = titlu;
  body.descriere = descriere || null;

  const resp = await fetch('/sarcini/' + id, {
    method: 'PUT',
    headers: authHeaders(),
    body: JSON.stringify(body)
  });

  if (resp.status === 401) { logout(); return; }
  if (resp.ok) loadTasks();
}

// ── Complete task ──────────────────────────────────────────

async function completeTask(id) {
  const resp = await fetch('/sarcini/' + id + '/finalizeaza', {
    method: 'PATCH',
    headers: authHeaders()
  });
  if (resp.status === 401) { logout(); return; }
  if (resp.ok) loadTasks();
}

// ── Delete task ────────────────────────────────────────────

async function deleteTask(id) {
  if (!confirm('Ești sigur că vrei să ștergi această sarcină?')) return;
  const resp = await fetch('/sarcini/' + id, {
    method: 'DELETE',
    headers: authHeaders()
  });
  if (resp.status === 401) { logout(); return; }
  if (resp.ok) loadTasks();
}
