/* =========================================================
   auth.js – registration, login, logout, auto-login
   ========================================================= */

import { showAlert, hideAlert } from './utils.js';
import { initDashboard } from './tasks.js';

// ── UI switching ───────────────────────────────────────────

export function switchToLogin() {
  document.getElementById('register-box').classList.add('d-none');
  document.getElementById('login-box').classList.remove('d-none');
}

export function switchToRegister() {
  document.getElementById('login-box').classList.add('d-none');
  document.getElementById('register-box').classList.remove('d-none');
}

export function showDashboard(email) {
  document.getElementById('auth-section').classList.add('d-none');
  document.getElementById('app-navbar').classList.remove('d-none');
  document.getElementById('dashboard-section').classList.remove('d-none');
  document.getElementById('user-email').textContent = email;
  initDashboard();
}

export function showAuthSection() {
  document.getElementById('app-navbar').classList.add('d-none');
  document.getElementById('dashboard-section').classList.add('d-none');
  document.getElementById('auth-section').classList.remove('d-none');
}

// ── Registration ───────────────────────────────────────────

export async function inregistrare() {
  const email  = document.getElementById('reg-email').value.trim();
  const parola = document.getElementById('reg-parola').value;
  hideAlert('register-alert');

  const resp = await fetch('/inregistrare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, parola })
  });

  const data = await resp.json();
  if (resp.ok) {
    showAlert('register-alert', data.mesaj, 'success');
    setTimeout(switchToLogin, 1500);
  } else {
    const msg = data.detail ?? 'Eroare la înregistrare.';
    showAlert('register-alert', Array.isArray(msg) ? msg.map(e => e.msg).join(' ') : msg);
  }
}

// ── Login ──────────────────────────────────────────────────

export async function autentificare() {
  const email  = document.getElementById('login-email').value.trim();
  const parola = document.getElementById('login-parola').value;
  hideAlert('login-alert');

  const body = new URLSearchParams();
  body.append('username', email);
  body.append('password', parola);

  const resp = await fetch('/autentificare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: body.toString()
  });

  const data = await resp.json();
  if (resp.ok) {
    localStorage.setItem('token', data.access_token);
    showDashboard(email);
  } else {
    showAlert('login-alert', data.detail ?? 'Credențiale incorecte.');
  }
}

// ── Logout ─────────────────────────────────────────────────

export function logout() {
  localStorage.removeItem('token');
  showAuthSection();
}

// ── Auto-login on page load ────────────────────────────────

export function tryAutoLogin() {
  const token = localStorage.getItem('token');
  if (!token) return;

  try {
    const parts = token.split('.');
    if (parts.length !== 3) throw new Error('invalid');
    const payload = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/')));
    const now = Math.floor(Date.now() / 1000);
    if (payload.exp && payload.exp < now) {
      localStorage.removeItem('token');
      return;
    }
    showDashboard(payload.sub ?? '');
  } catch {
    localStorage.removeItem('token');
  }
}
