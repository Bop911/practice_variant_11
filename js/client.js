// Сторінка гостя (client.html): перегляд номерів, заявка на бронювання, перегляд статусу.
// Усі дані читаються й записуються через HotelRepository (HTTP-запити до JSON Server).

import { HotelRepository } from './repository.js';
import { BookingContext, labelOf } from './booking-status.js';
import { ROOM_TYPES, validateBookingForm, calculateNights, calculateTotal, toISODate } from './validation.js';
import {
  escapeHtml, formatMoney, formatDate, formatDateTime,
  showMessage, clearMessage, showFieldErrors, clearFieldErrors, describeError,
} from './ui.js';

const repo = new HotelRepository();

const $ = (selector) => document.querySelector(selector);
const roomsList = $('#rooms-list');
const roomsMessage = $('#rooms-message');
const filtersForm = $('#room-filters');
const bookingForm = $('#booking-form');
const bookingMessage = $('#booking-message');
const bookingSubmit = $('#booking-submit');
const pricePreview = $('#price-preview');
const statusForm = $('#status-form');
const statusMessage = $('#status-message');
const statusResult = $('#status-result');
const statusRefresh = $('#status-refresh');

// Дані, отримані з сервера, лише для відображення (не є сховищем).
let rooms = [];
let currentStatusQuery = null;

// ---------- номери ----------

function currentFilters() {
  const data = new FormData(filtersForm);
  return {
    onlyActive: true,
    type: data.get('type') || undefined,
    minCapacity: data.get('minCapacity') || undefined,
    maxPrice: data.get('maxPrice') || undefined,
    sort: data.get('sort'),
  };
}

function roomCardHtml(room) {
  const amenities = (room.amenities ?? []).map((item) => `<li>${escapeHtml(item)}</li>`).join('');
  const selected = String(bookingForm.elements.roomId.value) === String(room.id);
  return `
    <article class="room-card${selected ? ' room-card--selected' : ''}" data-room-id="${room.id}">
      <div class="room-plate" aria-hidden="true">
        <span class="room-plate__number">${escapeHtml(room.number)}</span>
        <span class="room-plate__floor">${room.floor} поверх</span>
      </div>
      <div class="room-card__body">
        <div class="room-card__top">
          <h3 class="room-card__type">${escapeHtml(ROOM_TYPES[room.type] ?? room.type)}, номер ${escapeHtml(room.number)}</h3>
          <span class="room-card__price">${formatMoney(room.pricePerNight)} / доба</span>
        </div>
        <p class="room-card__meta">До ${room.capacity} гостей · ${room.floor} поверх</p>
        <p>${escapeHtml(room.description)}</p>
        <ul class="chips">${amenities}</ul>
        <button type="button" class="btn btn--primary btn--small" data-action="select-room" data-id="${room.id}">Забронювати</button>
      </div>
    </article>`;
}

function renderRooms() {
  if (rooms.length === 0) {
    roomsList.innerHTML = '<div class="empty">За вашими умовами номерів не знайдено. Змініть фільтри.</div>';
    return;
  }
  roomsList.innerHTML = rooms.map(roomCardHtml).join('');
}

function fillRoomSelect() {
  const select = bookingForm.elements.roomId;
  const previous = select.value;
  select.innerHTML = '<option value="">Оберіть номер</option>' + rooms
    .map((room) => `<option value="${room.id}">${escapeHtml(room.number)} — ${escapeHtml(ROOM_TYPES[room.type] ?? room.type)}, до ${room.capacity} гостей</option>`)
    .join('');
  if (rooms.some((room) => String(room.id) === previous)) select.value = previous;
}

async function loadRooms() {
  roomsList.setAttribute('aria-busy', 'true');
  roomsList.innerHTML = '<div class="loading">Завантаження номерів…</div>';
  clearMessage(roomsMessage);
  try {
    rooms = await repo.getRooms(currentFilters());
    fillRoomSelect();
    renderRooms();
  } catch (error) {
    rooms = [];
    roomsList.innerHTML = '';
    showMessage(roomsMessage, 'error', describeError(error));
  } finally {
    roomsList.setAttribute('aria-busy', 'false');
  }
}

function selectedRoom() {
  return rooms.find((room) => String(room.id) === String(bookingForm.elements.roomId.value)) ?? null;
}

roomsList.addEventListener('click', (event) => {
  const button = event.target.closest('[data-action="select-room"]');
  if (!button) return;
  bookingForm.elements.roomId.value = button.dataset.id;
  renderRooms();
  updatePricePreview();
  $('#booking').scrollIntoView({ behavior: 'smooth', block: 'start' });
  bookingForm.elements.checkIn.focus({ preventScroll: true });
});

filtersForm.addEventListener('input', loadRooms);
filtersForm.addEventListener('submit', (event) => event.preventDefault());
$('#reload-rooms').addEventListener('click', loadRooms);

// ---------- форма заявки ----------

function formValues() {
  return Object.fromEntries(new FormData(bookingForm).entries());
}

function updatePricePreview() {
  const room = selectedRoom();
  const { checkIn, checkOut } = formValues();
  const nights = calculateNights(checkIn, checkOut);
  if (room && nights > 0) {
    pricePreview.textContent = `${nights} діб × ${formatMoney(room.pricePerNight)} = ${formatMoney(calculateTotal(nights, room.pricePerNight))}`;
  } else {
    pricePreview.textContent = '—';
  }
}

bookingForm.elements.checkIn.min = toISODate();
bookingForm.elements.checkOut.min = toISODate();
bookingForm.addEventListener('input', (event) => {
  updatePricePreview();
  if (event.target.name === 'roomId') renderRooms();
});

bookingForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  clearMessage(bookingMessage);
  clearFieldErrors(bookingForm);

  const values = formValues();
  const check = validateBookingForm(values, selectedRoom());
  if (!check.valid) {
    const errors = { ...check.errors };
    if (errors.room) { errors.roomId = errors.room; delete errors.room; }
    showFieldErrors(bookingForm, errors);
    showMessage(bookingMessage, 'error', 'Перевірте поля форми: заявку не надіслано.');
    return;
  }

  bookingSubmit.disabled = true;
  bookingSubmit.textContent = 'Надсилання…';
  try {
    const created = await repo.createBooking({ ...values, roomId: Number(values.roomId) });
    // Підтвердження показуємо лише після успішної відповіді сервера.
    showMessage(
      bookingMessage, 'success',
      `Заявку №${created.id} створено. Поточний статус: «${new BookingContext(created).label}». Збережіть номер заявки та телефон для перевірки статусу.`,
    );
    bookingForm.reset();
    bookingForm.elements.guests.value = 1;
    pricePreview.textContent = '—';
    renderRooms();
    statusForm.elements.statusId.value = created.id;
    statusForm.elements.statusPhone.value = created.phone;
    await showStatus(created.id, created.phone);
  } catch (error) {
    if (error.kind === 'validation' && error.details) showFieldErrors(bookingForm, error.details);
    showMessage(bookingMessage, 'error', describeError(error));
  } finally {
    bookingSubmit.disabled = false;
    bookingSubmit.textContent = 'Надіслати заявку';
  }
});

// ---------- статус заявки ----------

function statusCardHtml(booking, room) {
  const context = new BookingContext(booking);
  const history = (booking.history ?? [])
    .map((item) => `<li>${formatDateTime(item.at)} — ${escapeHtml(labelOf(item.status))}</li>`)
    .join('');
  return `
    <h3>Заявка №${booking.id} <span class="badge badge--${context.status}">${escapeHtml(context.label)}</span></h3>
    <dl>
      <dt>Номер</dt><dd>${room ? `${escapeHtml(room.number)} (${escapeHtml(ROOM_TYPES[room.type] ?? room.type)})` : '—'}</dd>
      <dt>Гість</dt><dd>${escapeHtml(booking.guestName)}</dd>
      <dt>Проживання</dt><dd>${formatDate(booking.checkIn)} — ${formatDate(booking.checkOut)} (${booking.nights} діб)</dd>
      <dt>Гостей</dt><dd>${booking.guests}</dd>
      <dt>Вартість</dt><dd>${formatMoney(booking.totalPrice)}</dd>
    </dl>
    <strong>Історія статусів</strong>
    <ul class="timeline">${history}</ul>`;
}

async function showStatus(id, phone) {
  statusResult.hidden = true;
  clearMessage(statusMessage);
  showMessage(statusMessage, 'info', 'Завантаження статусу…');
  try {
    const booking = await repo.findBookingForGuest(id, phone);
    let room = null;
    try { room = await repo.getRoom(booking.roomId); } catch { /* номер міг бути видалений адміністратором */ }
    statusResult.innerHTML = statusCardHtml(booking, room);
    statusResult.hidden = false;
    clearMessage(statusMessage);
    currentStatusQuery = { id, phone };
    statusRefresh.disabled = false;
  } catch (error) {
    currentStatusQuery = null;
    statusRefresh.disabled = true;
    showMessage(statusMessage, 'error', describeError(error));
  }
}

statusForm.addEventListener('submit', (event) => {
  event.preventDefault();
  const { statusId, statusPhone } = Object.fromEntries(new FormData(statusForm).entries());
  showStatus(statusId, statusPhone);
});

statusRefresh.addEventListener('click', () => {
  if (currentStatusQuery) showStatus(currentStatusQuery.id, currentStatusQuery.phone);
});

loadRooms();
