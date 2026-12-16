import test from 'node:test';
import assert from 'node:assert/strict';
import { buildSummary, bookingsToCsv } from '../js/report.js';

const rooms = [
  { id: 1, number: '101', type: 'standard', isActive: true },
  { id: 2, number: '102', type: 'standard', isActive: true },
  { id: 3, number: '104', type: 'standard', isActive: false },
];
const bookings = [
  { id: 1, roomId: 1, guestName: 'А Б', phone: '+380501234567', checkIn: '2026-12-01', checkOut: '2026-12-05', guests: 1, nights: 4, totalPrice: 4800, status: 'checked_in' },
  { id: 2, roomId: 2, guestName: 'В, "Г"', phone: '+380501234568', checkIn: '2026-12-10', checkOut: '2026-12-11', guests: 1, nights: 1, totalPrice: 1200, status: 'cancelled' },
];

test('Звіт: виручка не враховує скасовані, завантаження рахується за активними номерами', () => {
  const s = buildSummary(rooms, bookings, '2026-12-02');
  assert.equal(s.revenue, 4800);
  assert.equal(s.nightsSold, 4);
  assert.equal(s.activeRooms, 2);
  assert.equal(s.occupiedToday, 1);
  assert.equal(s.occupancyPercent, 50);
  assert.equal(s.byStatus.cancelled, 1);
});

test('Звіт (граничний): порожні дані', () => {
  const s = buildSummary([], [], '2026-12-02');
  assert.equal(s.revenue, 0);
  assert.equal(s.occupancyPercent, 0);
});

test('CSV: екранування лапок і роздільників', () => {
  const csv = bookingsToCsv(bookings, rooms);
  assert.ok(csv.includes('"В, ""Г"""'));
  assert.equal(csv.split('\r\n').length, 3);
});
