// Звітність: підсумкові показники та експорт у CSV. Чисті функції без доступу до мережі.

import { ALL_STATUSES, stateFor } from './booking-status.js';
import { ROOM_TYPES } from './validation.js';

/**
 * Підсумкові показники для адміністратора.
 * today – дата РРРР-ММ-ДД, щодо якої рахується поточне завантаження.
 */
export function buildSummary(rooms, bookings, today) {
  const byStatus = Object.fromEntries(ALL_STATUSES.map((code) => [code, 0]));
  let revenue = 0;
  let nightsSold = 0;
  for (const booking of bookings) {
    if (Object.hasOwn(byStatus, booking.status)) byStatus[booking.status] += 1;
    // До виручки входять заявки, що не скасовані.
    if (booking.status !== 'cancelled') {
      revenue += booking.totalPrice;
      nightsSold += booking.nights;
    }
  }
  const activeRooms = rooms.filter((room) => room.isActive);
  const occupiedToday = bookings.filter(
    (b) => stateFor(b.status).blocksRoom && b.checkIn <= today && today < b.checkOut,
  ).length;
  const occupancyPercent = activeRooms.length === 0 ? 0 : Math.round((occupiedToday / activeRooms.length) * 100);
  return {
    totalRooms: rooms.length,
    activeRooms: activeRooms.length,
    totalBookings: bookings.length,
    byStatus,
    revenue,
    nightsSold,
    occupiedToday,
    occupancyPercent,
  };
}

function csvCell(value) {
  const text = String(value ?? '');
  return /[",;\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

/** CSV із заявками (роздільник «;» — коректно відкривається в українській локалізації Excel). */
export function bookingsToCsv(bookings, rooms) {
  const roomById = new Map(rooms.map((room) => [String(room.id), room]));
  const header = ['№', 'Номер', 'Категорія', 'Гість', 'Телефон', 'Заїзд', 'Виїзд', 'Діб', 'Гостей', 'Сума, грн', 'Статус'];
  const rows = bookings.map((b) => {
    const room = roomById.get(String(b.roomId));
    return [
      b.id,
      room?.number ?? '—',
      room ? ROOM_TYPES[room.type] ?? room.type : '—',
      b.guestName,
      b.phone,
      b.checkIn,
      b.checkOut,
      b.nights,
      b.guests,
      b.totalPrice,
      stateFor(b.status).label,
    ];
  });
  return '\uFEFF' + [header, ...rows].map((row) => row.map(csvCell).join(';')).join('\r\n');
}
