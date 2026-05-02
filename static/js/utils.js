/* =========================================================
   utils.js – shared helpers
   ========================================================= */

export function getToken() {
  return localStorage.getItem('token');
}

export function authHeaders() {
  return {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer ' + getToken()
  };
}

export function showAlert(id, message, type = 'danger') {
  const el = document.getElementById(id);
  el.className = 'alert-custom ' + type + ' show';
  el.textContent = message;
}

export function hideAlert(id) {
  const el = document.getElementById(id);
  el.className = 'alert-custom';
  el.textContent = '';
}
