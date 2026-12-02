// Інтеграційні перевірки Repository та патерну «Стан» на справжньому JSON Server 0.17.4.
// Тест запускає окремий екземпляр сервера на порту 5077 з тимчасовою копією db.seed.json,
// тому основний db.json не змінюється.
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { copyFileSync, mkdtempSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { HotelRepository } from '../js/repository.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const PORT = 5077;
const BASE = `http://localhost:${PORT}`;
const TODAY = '2026-12-02';
let server;
let dir;
const repo = new HotelRepository(BASE);

async function waitForServer() {
  for (let i = 0; i < 50; i += 1) {
    try { if ((await fetch(`${BASE}/rooms`)).ok) return; } catch { /* ще не готовий */ }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error('JSON Server не запустився');
}

// JSON Server записує зміни у файл із невеликою затримкою після відповіді,
// тому перед зупинкою сервера чекаємо, поки запис з’явиться у db.json.
async function waitForBookingInFile(id) {
  for (let i = 0; i < 50; i += 1) {
    const db = JSON.parse(readFileSync(join(dir, 'db.json'), 'utf8'));
    if (db.bookings.some((b) => b.id === id)) return;
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error('Запис не з’явився у db.json');
}

before(async () => {
  dir = mkdtempSync(join(tmpdir(), 'hotel-test-'));
  copyFileSync(join(root, 'db.seed.json'), join(dir, 'db.json'));
  server = spawn(process.execPath, [join(root, 'node_modules/json-server/lib/cli/bin.js'), '--watch', join(dir, 'db.json'), '--port', String(PORT)], { stdio: 'ignore' });
  await waitForServer();
});

after(() => {
  server?.kill();
  rmSync(dir, { recursive: true, force: true });
});

const guest = (over = {}) => ({
  roomId: 5, checkIn: '2027-01-10', checkOut: '2027-01-13', guests: 2,
  guestName: 'Тарас Петренко', phone: '0501112233', email: '', comment: '', ...over,
});

test('GET: список активних номерів без неактивних, сортування за ціною', async () => {
  const rooms = await repo.getRooms({ onlyActive: true, sort: 'price_asc' });
  assert.equal(rooms.length, 7);
  assert.ok(rooms.every((r) => r.isActive));
  assert.deepEqual(rooms.map((r) => r.pricePerNight), [...rooms.map((r) => r.pricePerNight)].sort((a, b) => a - b));
});

test('POST: створення заявки зі статусом «new», розрахунком вартості та історією', async () => {
  const created = await repo.createBooking(guest(), TODAY);
  assert.equal(created.status, 'new');
  assert.equal(created.nights, 3);
  assert.equal(created.totalPrice, 3 * 1700);
  assert.equal(created.phone, '+380501112233');
  assert.equal(created.history.length, 1);
  assert.ok(Number.isInteger(created.id));
  const stored = await repo.getBooking(created.id);
  assert.equal(stored.guestName, 'Тарас Петренко');
});

test('Правило (негативний): перетин дат із активною заявкою відхиляється, день виїзду вільний', async () => {
  await assert.rejects(repo.createBooking(guest({ checkIn: '2027-01-12', checkOut: '2027-01-14' }), TODAY), (e) => e.kind === 'rule' && /заброньовано/.test(e.message));
  const ok = await repo.createBooking(guest({ checkIn: '2027-01-13', checkOut: '2027-01-15' }), TODAY);
  assert.equal(ok.status, 'new');
});

test('Правило: скасована заявка звільняє номер', async () => {
  const b = await repo.createBooking(guest({ roomId: 6, guests: 4 }), TODAY);
  await repo.updateBookingStatus(b.id, 'cancelled');
  const again = await repo.createBooking(guest({ roomId: 6, guests: 4 }), TODAY);
  assert.equal(again.status, 'new');
});

test('Валідація (негативний): гостей більше за місткість → kind=validation, запис не створено', async () => {
  const before = (await repo.getBookings()).length;
  await assert.rejects(repo.createBooking(guest({ guests: 9 }), TODAY), (e) => e.kind === 'validation' && Boolean(e.details.guests));
  assert.equal((await repo.getBookings()).length, before);
});

test('Правило (негативний): неактивний номер не можна бронювати', async () => {
  await assert.rejects(repo.createBooking(guest({ roomId: 3, guests: 1 }), TODAY), (e) => e.kind === 'rule');
});

test('PATCH: зміна статусу зберігається в db.json та доповнює історію', async () => {
  const b = await repo.createBooking(guest({ roomId: 7, guests: 2 }), TODAY);
  const confirmed = await repo.updateBookingStatus(b.id, 'confirmed');
  assert.equal(confirmed.status, 'confirmed');
  const reread = await repo.getBooking(b.id);
  assert.deepEqual(reread.history.map((h) => h.status), ['new', 'confirmed']);
});

test('Стан (негативний): new → checked_in заборонено, статус у db.json не змінюється', async () => {
  const b = await repo.createBooking(guest({ roomId: 8, guests: 3 }), TODAY);
  await assert.rejects(repo.updateBookingStatus(b.id, 'checked_in'), (e) => e.kind === 'rule');
  assert.equal((await repo.getBooking(b.id)).status, 'new');
});

test('PATCH (негативний): відсутня заявка → not_found', async () => {
  await assert.rejects(repo.updateBookingStatus(9999, 'confirmed'), (e) => e.kind === 'not_found');
});

test('Номери: створення, редагування, унікальність номера кімнати', async () => {
  const room = await repo.createRoom({ number: '401', type: 'comfort', capacity: 2, pricePerNight: 2000, floor: 4, description: '', amenities: [], isActive: true });
  assert.ok(Number.isInteger(room.id));
  const updated = await repo.updateRoom(room.id, { pricePerNight: 2100 });
  assert.equal(updated.pricePerNight, 2100);
  await assert.rejects(repo.createRoom({ number: '401', type: 'comfort', capacity: 2, pricePerNight: 1, floor: 4, description: '', amenities: [], isActive: true }), (e) => e.kind === 'rule');
  await repo.deleteRoom(room.id);
  await assert.rejects(repo.getRoom(room.id), (e) => e.kind === 'not_found');
});

test('Видалення (негативний): номер із заявками видаляти заборонено', async () => {
  await assert.rejects(repo.deleteRoom(1), (e) => e.kind === 'rule' && /пов’язані заявки/.test(e.message));
  assert.equal((await repo.getRoom(1)).number, '101');
});

test('Дані зберігаються після перезапуску JSON Server', async () => {
  const created = await repo.createBooking(guest({ roomId: 2, guests: 2, checkIn: '2027-02-01', checkOut: '2027-02-03' }), TODAY);
  await waitForBookingInFile(created.id);
  server.kill();
  await new Promise((r) => setTimeout(r, 500));
  server = spawn(process.execPath, [join(root, 'node_modules/json-server/lib/cli/bin.js'), '--watch', join(dir, 'db.json'), '--port', String(PORT)], { stdio: 'ignore' });
  await waitForServer();
  const stored = await repo.getBooking(created.id);
  assert.equal(stored.guestName, 'Тарас Петренко');
});

test('Сервер зупинено → kind=network', async () => {
  server.kill();
  await new Promise((r) => setTimeout(r, 500));
  await assert.rejects(repo.getRooms(), (e) => e.kind === 'network');
});
