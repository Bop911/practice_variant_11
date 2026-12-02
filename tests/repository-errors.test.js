// Перевірка обробки помилок у Repository за допомогою підставної функції fetch.
import test from 'node:test';
import assert from 'node:assert/strict';
import { HotelRepository, ApiError } from '../js/repository.js';

const jsonResponse = (status, body) => ({ ok: status >= 200 && status < 300, status, json: async () => body });

test('Repository (негативний): сервер недоступний → ApiError kind=network', async () => {
  const repo = new HotelRepository('http://x', async () => { throw new TypeError('Failed to fetch'); });
  await assert.rejects(repo.getRooms(), (e) => e instanceof ApiError && e.kind === 'network' && /JSON Server/.test(e.message));
});

test('Repository (негативний): HTTP 500 → kind=http', async () => {
  const repo = new HotelRepository('http://x', async () => jsonResponse(500, {}));
  await assert.rejects(repo.getBookings(), (e) => e.kind === 'http' && e.status === 500);
});

test('Repository (негативний): відсутній запис → kind=not_found', async () => {
  const repo = new HotelRepository('http://x', async () => jsonResponse(404, {}));
  await assert.rejects(repo.getRoom(999), (e) => e.kind === 'not_found');
});

test('Repository (негативний): некоректний JSON у відповіді', async () => {
  const repo = new HotelRepository('http://x', async () => ({ ok: true, status: 200, json: async () => { throw new SyntaxError('bad'); } }));
  await assert.rejects(repo.getRooms(), (e) => e.kind === 'http' && /некоректну/.test(e.message));
});

test('Repository: формує запит із фільтрами та сортуванням', async () => {
  let url;
  const repo = new HotelRepository('http://x/', async (u) => { url = u; return jsonResponse(200, []); });
  await repo.getRooms({ onlyActive: true, type: 'suite', minCapacity: 2, maxPrice: 4000, sort: 'price_desc' });
  assert.equal(url, 'http://x/rooms?isActive=true&type=suite&capacity_gte=2&pricePerNight_lte=4000&_sort=pricePerNight&_order=desc');
});

test('Repository (негативний): телефон не збігається → загальне повідомлення «не знайдено»', async () => {
  const booking = { id: 1, phone: '+380501234567' };
  const repo = new HotelRepository('http://x', async () => jsonResponse(200, booking));
  await assert.rejects(repo.findBookingForGuest(1, '0670000000'), (e) => e.kind === 'not_found');
  assert.deepEqual(await repo.findBookingForGuest(1, '050 123 45 67'), booking);
});
