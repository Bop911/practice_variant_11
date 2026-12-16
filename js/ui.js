// Спільні допоміжні функції інтерфейсу для client.html та admin.html.

import { LOCALE, CURRENCY_LABEL } from './config.js';

export function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export function formatMoney(value) {
  return `${Number(value).toLocaleString(LOCALE)} ${CURRENCY_LABEL}`;
}

export function formatDate(iso) {
  if (!iso) return '—';
  const [y, m, d] = String(iso).slice(0, 10).split('-');
  return `${d}.${m}.${y}`;
}

export function formatDateTime(iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString(LOCALE, { dateStyle: 'short', timeStyle: 'short' });
}

/**
 * Показує повідомлення в контейнері-«живій області».
 * type: 'info' | 'success' | 'error'
 */
export function showMessage(element, type, text) {
  element.hidden = false;
  element.className = `message message--${type}`;
  element.textContent = text;
}

export function clearMessage(element) {
  element.hidden = true;
  element.textContent = '';
  element.className = 'message';
}

/** Виводить помилки валідації під відповідними полями форми (елементи [data-error-for]). */
export function showFieldErrors(form, errors) {
  for (const holder of form.querySelectorAll('[data-error-for]')) {
    const name = holder.dataset.errorFor;
    const message = errors[name] ?? '';
    holder.textContent = message;
    const field = form.elements[name];
    if (field && 'setAttribute' in field) {
      if (message) field.setAttribute('aria-invalid', 'true');
      else field.removeAttribute('aria-invalid');
    }
  }
  const first = Object.keys(errors).map((name) => form.elements[name]).find(Boolean);
  if (first && typeof first.focus === 'function') first.focus();
}

export function clearFieldErrors(form) {
  showFieldErrors(form, {});
}

/** Текст помилки для користувача за типом ApiError. */
export function describeError(error) {
  if (error && typeof error.kind === 'string') return error.message;
  return 'Сталася неочікувана помилка. Спробуйте ще раз.';
}
