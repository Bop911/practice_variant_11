// Сторінка адміністратора (admin.html): заявки, номери, звіт.
// Дані читаються й змінюються лише через HotelRepository (GET, POST, PATCH, DELETE до JSON Server).

import { HotelRepository } from './repository.js';
import { BookingContext, labelOf } from './booking-status.js';
import { ROOM_TYPES, validateRoomForm, toISODate } from './validation.js';
import { buildSummary, bookingsToCsv } from './report.js';
import {
  escapeHtml, formatMoney, formatDate, formatDateTime,
  showMessage, clearMessage, showFieldErrors, clearFieldErrors, describeError,
} from './ui.js';

const repo = new HotelRepository();
const $ = (selector) => document.querySelector(selector);

const adminMessage = $('#admin-message');
const bookingsTable = $('#bookings-table');
const bookingFilters = $('#booking-filters');
const roomsTable = $('#rooms-table');
const roomForm = $('#room-form');
const roomMessage = $('#room-message');
const roomSave = $('#room-save');
const roomCancel = $('#room-cancel');
const reportContent = $('#report-content');
const dialog = $('#confirm-dialog');

// Копії даних сервера для відображення та експорту.
let rooms = [];
let bookings = [];

// ---------- вкладки ----------

const tabs = [...document.querySelectorAll('[role="tab"]')];
function activateTab(tab) {
  for (const t of tabs) {
    const active = t === tab;
    t.setAttribute('aria-selected', String(active));
    t.tabIndex = active ? 0 : -1;
    document.getElementById(t.getAttribute('aria-controls')).hidden = !active;
  }
  clearMessage(adminMessage);
  if (tab.id === 'tab-bookings') loadBookings();
  if (tab.id === 'tab-rooms') loadRooms();
  if (tab.id === 'tab-report') loadReport();
}
tabs.forEach((tab, index) => {
  tab.addEventListener('click', () => activateTab(tab));
  tab.addEventListener('keydown', (event) => {
    const shift = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!shift) return;
    const next = tabs[(index + shift + tabs.length) % tabs.length];
    next.focus();
    activateTab(next);
  });
});

// ---------- діалог підтвердження ----------

function confirmAction(title, text, yesLabel) {
  $('#confirm-title').textContent = title;
  $('#confirm-text').textContent = text;
  $('#confirm-yes').textContent = yesLabel;
  return new Promise((resolve) => {
    dialog.addEventListener('close', () => resolve(dialog.returnValue === 'confirm'), { once: true });
    dialog.returnValue = 'cancel';
    dialog.showModal();
  });
}

// ---------- заявки ----------

function roomLabel(roomId) {
  const room = rooms.find((r) => String(r.id) === String(roomId));
  return room ? `${escapeHtml(room.number)} <span class="sub">${escapeHtml(ROOM_TYPES[room.type] ?? room.type)}</span>` : '—';
}

function bookingRowHtml(booking) {
  const context = new BookingContext(booking);
  const actions = context.availableTransitions()
    .map((t) => `<button type="button" class="btn btn--small ${t.code === 'cancelled' ? 'btn--ghost' : 'btn--primary'}" data-action="status" data-id="${booking.id}" data-target="${t.code}">${t.action}</button>`)
    .join('');
  const history = (booking.history ?? [])
    .map((h) => `<li>${formatDateTime(h.at)} — ${escapeHtml(labelOf(h.status))}</li>`)
    .join('');
  return `
    <tr>
      <td data-label="№"><div class="cell">${booking.id}</div></td>
      <td data-label="Гість"><div class="cell">${escapeHtml(booking.guestName)}<div class="sub">${escapeHtml(booking.phone)}${booking.email ? ' · ' + escapeHtml(booking.email) : ''}</div>
        ${booking.comment ? `<div class="sub">«${escapeHtml(booking.comment)}»</div>` : ''}</div></td>
      <td data-label="Номер"><div class="cell">${roomLabel(booking.roomId)}</div></td>
      <td data-label="Проживання"><div class="cell">${formatDate(booking.checkIn)} — ${formatDate(booking.checkOut)}<div class="sub">${booking.nights} діб, ${booking.guests} гост.</div></div></td>
      <td data-label="Сума"><div class="cell">${formatMoney(booking.totalPrice)}</div></td>
      <td data-label="Статус"><div class="cell"><span class="badge badge--${context.status}">${escapeHtml(context.label)}</span>
        <details class="history"><summary>Історія</summary><ul class="timeline">${history}</ul></details></div></td>
      <td data-label="Дії"><div class="cell"><div class="row-actions">${actions || '<span class="sub">Дій немає</span>'}</div></div></td>
    </tr>`;
}

function renderBookings() {
  if (bookings.length === 0) {
    bookingsTable.innerHTML = '<div class="empty">Заявок за цими умовами немає.</div>';
    return;
  }
  bookingsTable.innerHTML = `
    <table class="data">
      <thead><tr><th>№</th><th>Гість</th><th>Номер</th><th>Проживання</th><th>Сума</th><th>Статус</th><th>Дії</th></tr></thead>
      <tbody>${bookings.map(bookingRowHtml).join('')}</tbody>
    </table>`;
}

function bookingFiltersValue() {
  const data = new FormData(bookingFilters);
  return {
    status: data.get('status') || undefined,
    guestName: String(data.get('guestName') ?? '').trim() || undefined,
    sort: data.get('sort'),
  };
}

async function loadBookings() {
  bookingsTable.setAttribute('aria-busy', 'true');
  bookingsTable.innerHTML = '<div class="loading">Завантаження заявок…</div>';
  try {
    [rooms, bookings] = await Promise.all([repo.getRooms(), repo.getBookings(bookingFiltersValue())]);
    renderBookings();
  } catch (error) {
    bookingsTable.innerHTML = '';
    showMessage(adminMessage, 'error', describeError(error));
  } finally {
    bookingsTable.setAttribute('aria-busy', 'false');
  }
}

bookingsTable.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-action="status"]');
  if (!button) return;
  const { id, target } = button.dataset;
  if (target === 'cancelled') {
    const ok = await confirmAction('Скасувати заявку?', `Заявку №${id} буде скасовано. Повернути її в роботу після цього неможливо.`, 'Скасувати заявку');
    if (!ok) return;
  }
  button.disabled = true;
  try {
    await repo.updateBookingStatus(id, target);
    showMessage(adminMessage, 'success', `Статус заявки №${id} змінено на «${labelOf(target)}».`);
  } catch (error) {
    showMessage(adminMessage, 'error', describeError(error));
  }
  await loadBookings();
});

bookingFilters.addEventListener('input', loadBookings);
bookingFilters.addEventListener('submit', (event) => event.preventDefault());
$('#reload-bookings').addEventListener('click', loadBookings);

$('#export-csv').addEventListener('click', () => {
  if (bookings.length === 0) {
    showMessage(adminMessage, 'error', 'Немає заявок для експорту.');
    return;
  }
  const blob = new Blob([bookingsToCsv(bookings, rooms)], { type: 'text/csv;charset=utf-8' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = `bookings-${toISODate()}.csv`;
  link.click();
  URL.revokeObjectURL(link.href);
  showMessage(adminMessage, 'success', `Експортовано заявок: ${bookings.length}.`);
});

// ---------- номери ----------

function roomRowHtml(room) {
  return `
    <tr>
      <td data-label="Номер"><div class="cell"><strong>${escapeHtml(room.number)}</strong><div class="sub">${room.floor} поверх</div></div></td>
      <td data-label="Категорія"><div class="cell">${escapeHtml(ROOM_TYPES[room.type] ?? room.type)}<div class="sub">до ${room.capacity} гостей</div></div></td>
      <td data-label="Ціна"><div class="cell">${formatMoney(room.pricePerNight)}</div></td>
      <td data-label="Стан"><div class="cell"><span class="badge ${room.isActive ? 'badge--confirmed' : 'badge--off'}">${room.isActive ? 'Доступний' : 'Недоступний'}</span></div></td>
      <td data-label="Дії"><div class="cell"><div class="row-actions">
        <button type="button" class="btn btn--small btn--ghost" data-action="edit" data-id="${room.id}">Редагувати</button>
        <button type="button" class="btn btn--small btn--ghost" data-action="toggle" data-id="${room.id}">${room.isActive ? 'Деактивувати' : 'Активувати'}</button>
        <button type="button" class="btn btn--small btn--danger" data-action="delete" data-id="${room.id}">Видалити</button>
      </div></div></td>
    </tr>`;
}

function renderRooms() {
  if (rooms.length === 0) {
    roomsTable.innerHTML = '<div class="empty">У системі ще немає номерів. Додайте перший за допомогою форми.</div>';
    return;
  }
  roomsTable.innerHTML = `
    <table class="data">
      <thead><tr><th>Номер</th><th>Категорія</th><th>Ціна за добу</th><th>Стан</th><th>Дії</th></tr></thead>
      <tbody>${rooms.map(roomRowHtml).join('')}</tbody>
    </table>`;
}

async function loadRooms() {
  roomsTable.setAttribute('aria-busy', 'true');
  roomsTable.innerHTML = '<div class="loading">Завантаження номерів…</div>';
  try {
    rooms = await repo.getRooms();
    renderRooms();
  } catch (error) {
    roomsTable.innerHTML = '';
    showMessage(adminMessage, 'error', describeError(error));
  } finally {
    roomsTable.setAttribute('aria-busy', 'false');
  }
}

function resetRoomForm() {
  roomForm.reset();
  roomForm.elements.id.value = '';
  roomForm.elements.isActive.checked = true;
  $('#room-form-title').textContent = 'Новий номер';
  roomSave.textContent = 'Додати номер';
  roomCancel.hidden = true;
  clearFieldErrors(roomForm);
}

function startEditRoom(room) {
  const f = roomForm.elements;
  f.id.value = room.id;
  f.number.value = room.number;
  f.type.value = room.type;
  f.capacity.value = room.capacity;
  f.pricePerNight.value = room.pricePerNight;
  f.floor.value = room.floor;
  f.description.value = room.description ?? '';
  f.amenities.value = (room.amenities ?? []).join(', ');
  f.isActive.checked = room.isActive;
  $('#room-form-title').textContent = `Редагування номера ${room.number}`;
  roomSave.textContent = 'Зберегти зміни';
  roomCancel.hidden = false;
  clearFieldErrors(roomForm);
  clearMessage(roomMessage);
  f.number.focus();
}

roomForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  clearMessage(roomMessage);
  clearFieldErrors(roomForm);
  const data = Object.fromEntries(new FormData(roomForm).entries());
  const check = validateRoomForm({ ...data, isActive: roomForm.elements.isActive.checked });
  if (!check.valid) {
    showFieldErrors(roomForm, check.errors);
    showMessage(roomMessage, 'error', 'Перевірте поля форми: зміни не збережено.');
    return;
  }
  roomSave.disabled = true;
  try {
    if (data.id) {
      await repo.updateRoom(data.id, check.value);
      showMessage(roomMessage, 'success', `Зміни для номера ${check.value.number} збережено.`);
    } else {
      await repo.createRoom(check.value);
      showMessage(roomMessage, 'success', `Номер ${check.value.number} додано.`);
    }
    const text = roomMessage.textContent;
    resetRoomForm();
    showMessage(roomMessage, 'success', text);
    await loadRooms();
  } catch (error) {
    showMessage(roomMessage, 'error', describeError(error));
  } finally {
    roomSave.disabled = false;
  }
});

roomCancel.addEventListener('click', () => { resetRoomForm(); clearMessage(roomMessage); });
$('#reload-rooms').addEventListener('click', loadRooms);

roomsTable.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-action]');
  if (!button) return;
  const room = rooms.find((r) => String(r.id) === button.dataset.id);
  if (!room) return;
  clearMessage(adminMessage);

  if (button.dataset.action === 'edit') {
    startEditRoom(room);
    return;
  }
  try {
    if (button.dataset.action === 'toggle') {
      await repo.updateRoom(room.id, { isActive: !room.isActive });
      showMessage(adminMessage, 'success', `Номер ${room.number}: ${room.isActive ? 'деактивовано' : 'активовано'}.`);
    } else if (button.dataset.action === 'delete') {
      const ok = await confirmAction('Видалити номер?', `Номер ${room.number} буде видалено без можливості відновлення. Номер із заявками видалити не вдасться.`, 'Видалити номер');
      if (!ok) return;
      await repo.deleteRoom(room.id);
      showMessage(adminMessage, 'success', `Номер ${room.number} видалено.`);
    }
  } catch (error) {
    showMessage(adminMessage, 'error', describeError(error));
  }
  await loadRooms();
});

// ---------- звіт ----------

async function loadReport() {
  reportContent.setAttribute('aria-busy', 'true');
  reportContent.innerHTML = '<div class="loading">Підготовка звіту…</div>';
  try {
    const [allRooms, allBookings] = await Promise.all([repo.getRooms(), repo.getBookings()]);
    const s = buildSummary(allRooms, allBookings, toISODate());
    const item = (value, label) => `<div class="summary__item"><div class="summary__value">${value}</div><div class="summary__label">${label}</div></div>`;
    const statusRows = Object.entries(s.byStatus)
      .map(([code, count]) => `<tr><td data-label="Статус"><div class="cell"><span class="badge badge--${code}">${escapeHtml(labelOf(code))}</span></div></td><td data-label="Кількість"><div class="cell">${count}</div></td></tr>`)
      .join('');
    reportContent.innerHTML = `
      <div class="summary">
        ${item(s.totalBookings, 'усього заявок')}
        ${item(formatMoney(s.revenue), 'сума за нескасованими заявками')}
        ${item(s.nightsSold, 'діб проживання')}
        ${item(`${s.activeRooms} з ${s.totalRooms}`, 'номерів доступні')}
        ${item(`${s.occupancyPercent} %`, `завантаження сьогодні (${s.occupiedToday} номерів)`)}
      </div>
      <table class="data">
        <thead><tr><th>Статус</th><th>Кількість заявок</th></tr></thead>
        <tbody>${statusRows}</tbody>
      </table>`;
  } catch (error) {
    reportContent.innerHTML = '';
    showMessage(adminMessage, 'error', describeError(error));
  } finally {
    reportContent.setAttribute('aria-busy', 'false');
  }
}

loadBookings();
