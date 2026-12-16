import test from 'node:test';
import assert from 'node:assert/strict';
import {
  calculateNights, calculateTotal, rangesOverlap, normalizePhone,
  validateBookingForm, validateRoomForm,
} from '../js/validation.js';

const room = { id: 1, capacity: 2, pricePerNight: 1200 };
const today = '2026-12-02';
const good = {
  checkIn: '2026-12-10', checkOut: '2026-12-13', guests: '2',
  guestName: 'Олена Коваленко', phone: '050 123-45-67', email: 'o@example.com', comment: '',
};

test('Ночі та вартість', () => {
  assert.equal(calculateNights('2026-12-10', '2026-12-13'), 3);
  assert.equal(calculateNights('2026-12-31', '2027-01-02'), 2);
  assert.equal(calculateNights('2026-12-13', '2026-12-10'), -3);
  assert.equal(calculateTotal(3, 1200), 3600);
});

test('Перетин інтервалів: день виїзду не блокує день заїзду', () => {
  assert.equal(rangesOverlap('2026-12-10', '2026-12-13', '2026-12-13', '2026-12-15'), false);
  assert.equal(rangesOverlap('2026-12-10', '2026-12-13', '2026-12-12', '2026-12-15'), true);
});

test('Телефон нормалізується', () => {
  assert.equal(normalizePhone('+380501234567'), '+380501234567');
  assert.equal(normalizePhone('050 123-45-67'), '+380501234567');
  assert.equal(normalizePhone('(050)1234567'), '+380501234567');
  assert.equal(normalizePhone('12345'), null);
  assert.equal(normalizePhone('+1 202 555 0143'), null);
});

test('Форма бронювання: коректні дані проходять і нормалізуються', () => {
  const r = validateBookingForm(good, room, today);
  assert.equal(r.valid, true);
  assert.equal(r.nights, 3);
  assert.equal(r.value.phone, '+380501234567');
  assert.equal(r.value.guests, 2);
});

test('Форма бронювання (негативний): порожні обов’язкові поля', () => {
  const r = validateBookingForm({ guests: '' }, room, today);
  assert.equal(r.valid, false);
  for (const field of ['checkIn', 'checkOut', 'guests', 'guestName', 'phone']) {
    assert.ok(r.errors[field], `немає помилки для ${field}`);
  }
});

test('Форма бронювання (граничний): дата в минулому, виїзд раніше заїзду, понад 30 діб', () => {
  assert.ok(validateBookingForm({ ...good, checkIn: '2026-12-01' }, room, today).errors.checkIn);
  assert.ok(validateBookingForm({ ...good, checkOut: '2026-12-10' }, room, today).errors.checkOut);
  assert.ok(validateBookingForm({ ...good, checkOut: '2027-02-01' }, room, today).errors.checkOut);
  assert.equal(validateBookingForm({ ...good, checkIn: '2026-12-02', checkOut: '2027-01-01' }, room, today).valid, true); // рівно 30 діб
});

test('Форма бронювання (граничний): гостей більше за місткість, дробове число', () => {
  assert.ok(validateBookingForm({ ...good, guests: '3' }, room, today).errors.guests);
  assert.ok(validateBookingForm({ ...good, guests: '1.5' }, room, today).errors.guests);
  assert.ok(validateBookingForm({ ...good, guests: '0' }, room, today).errors.guests);
});

test('Форма бронювання: неправильні ім’я та пошта', () => {
  assert.ok(validateBookingForm({ ...good, guestName: '123' }, room, today).errors.guestName);
  assert.ok(validateBookingForm({ ...good, email: 'abc' }, room, today).errors.email);
});

test('Форма номера: правило «ціна — додатне ціле»', () => {
  const ok = { number: '401', type: 'comfort', capacity: '2', pricePerNight: '1500', floor: '4', description: '', amenities: 'Wi-Fi, Сейф', isActive: true };
  const r = validateRoomForm(ok);
  assert.equal(r.valid, true);
  assert.deepEqual(r.value.amenities, ['Wi-Fi', 'Сейф']);
  for (const bad of ['0', '-5', '99.5', 'abc', '']) {
    assert.ok(validateRoomForm({ ...ok, pricePerNight: bad }).errors.pricePerNight, `ціна «${bad}»`);
  }
  assert.ok(validateRoomForm({ ...ok, capacity: '11' }).errors.capacity);
  assert.ok(validateRoomForm({ ...ok, type: 'villa' }).errors.type);
});
