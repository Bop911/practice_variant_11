// Патерн «Репозиторій» (Repository): шар предметних операцій над сутностями «номер» і «бронювання».
// Увесь доступ до JSON Server (fetch, адреси, обробка HTTP-помилок) зосереджено тут.
// Код інтерфейсу (client.js, admin.js) викликає методи на кшталт getRooms() чи createBooking()
// і нічого не знає про адреси та формат запитів.

import { API_URL } from './config.js';
import { BookingContext, InvalidTransitionError, stateFor, ALL_STATUSES } from './booking-status.js';
import { calculateTotal, normalizePhone, rangesOverlap, validateBookingForm, toISODate } from './validation.js';

/**
 * Помилка роботи з даними.
 * kind: 'network' – сервер недоступний; 'http' – сервер повернув помилку;
 *       'not_found' – запис відсутній; 'rule' – порушено правило предметної області;
 *       'validation' – некоректні вхідні дані (details містить помилки за полями).
 */
export class ApiError extends Error {
  constructor(message, { kind = 'http', status = null, details = null, cause } = {}) {
    super(message, { cause });
    this.name = 'ApiError';
    this.kind = kind;
    this.status = status;
    this.details = details;
  }
}

export class HotelRepository {
  #baseUrl;
  #fetch;

  constructor(baseUrl = API_URL, fetchImpl = (...args) => fetch(...args)) {
    this.#baseUrl = baseUrl.replace(/\/+$/, '');
    this.#fetch = fetchImpl;
  }

  // ---------- низький рівень ----------

  async #request(path, { method = 'GET', body } = {}) {
    let response;
    try {
      response = await this.#fetch(`${this.#baseUrl}${path}`, {
        method,
        headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (error) {
      throw new ApiError('Сервер недоступний. Перевірте, чи запущено JSON Server (npm run api).', {
        kind: 'network',
        cause: error,
      });
    }
    if (response.status === 404) {
      throw new ApiError('Запис не знайдено.', { kind: 'not_found', status: 404 });
    }
    if (!response.ok) {
      throw new ApiError(`Сервер повернув помилку (HTTP ${response.status}).`, {
        kind: 'http',
        status: response.status,
      });
    }
    try {
      return await response.json();
    } catch (error) {
      throw new ApiError('Сервер повернув некоректну відповідь.', { kind: 'http', cause: error });
    }
  }

  static #query(params) {
    const search = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null && value !== '') search.set(key, value);
    }
    const text = search.toString();
    return text ? `?${text}` : '';
  }

  // ---------- номери (пропозиції) ----------

  /**
   * Список номерів.
   * filters: { onlyActive, type, minCapacity, maxPrice, sort: 'price_asc' | 'price_desc' | 'number' }
   */
  getRooms(filters = {}) {
    const sorts = {
      price_asc: { _sort: 'pricePerNight', _order: 'asc' },
      price_desc: { _sort: 'pricePerNight', _order: 'desc' },
      number: { _sort: 'number', _order: 'asc' },
    };
    const query = HotelRepository.#query({
      isActive: filters.onlyActive ? 'true' : undefined,
      type: filters.type,
      capacity_gte: filters.minCapacity,
      pricePerNight_lte: filters.maxPrice,
      ...(sorts[filters.sort] ?? sorts.number),
    });
    return this.#request(`/rooms${query}`);
  }

  getRoom(id) {
    return this.#request(`/rooms/${encodeURIComponent(id)}`);
  }

  async createRoom(room) {
    await this.#assertRoomNumberFree(room.number);
    return this.#request('/rooms', { method: 'POST', body: room });
  }

  async updateRoom(id, patch) {
    await this.getRoom(id);
    if (patch.number !== undefined) await this.#assertRoomNumberFree(patch.number, id);
    return this.#request(`/rooms/${encodeURIComponent(id)}`, { method: 'PATCH', body: patch });
  }

  /**
   * Правило: номер із будь-якими пов’язаними заявками видаляти заборонено,
   * щоб не втратити історію бронювань. Замість видалення номер можна деактивувати.
   */
  async deleteRoom(id) {
    await this.getRoom(id);
    const related = await this.getBookings({ roomId: id });
    if (related.length > 0) {
      throw new ApiError(
        `Номер має пов’язані заявки (${related.length}), тому видалення заборонено. Деактивуйте номер, щоб приховати його від клієнтів.`,
        { kind: 'rule' },
      );
    }
    await this.#request(`/rooms/${encodeURIComponent(id)}`, { method: 'DELETE' });
  }

  async #assertRoomNumberFree(number, ignoreId = null) {
    const same = await this.#request(`/rooms${HotelRepository.#query({ number })}`);
    const conflict = same.find((room) => String(room.id) !== String(ignoreId));
    if (conflict) {
      throw new ApiError(`Номер із кімнатою «${number}» уже існує.`, { kind: 'rule' });
    }
  }

  // ---------- заявки (бронювання) ----------

  /**
   * Список заявок.
   * filters: { status, roomId, guestName, sort: 'created_desc' | 'created_asc' | 'checkin_asc' }
   */
  getBookings(filters = {}) {
    const sorts = {
      created_desc: { _sort: 'createdAt', _order: 'desc' },
      created_asc: { _sort: 'createdAt', _order: 'asc' },
      checkin_asc: { _sort: 'checkIn', _order: 'asc' },
    };
    const query = HotelRepository.#query({
      status: filters.status,
      roomId: filters.roomId,
      guestName_like: filters.guestName,
      ...(sorts[filters.sort] ?? sorts.created_desc),
    });
    return this.#request(`/bookings${query}`);
  }

  getBooking(id) {
    return this.#request(`/bookings/${encodeURIComponent(id)}`);
  }

  /** Перегляд статусу гостем: номер заявки + телефон. Не розкриває, що саме не збіглося. */
  async findBookingForGuest(id, phone) {
    const normalized = normalizePhone(phone);
    const notFound = new ApiError('Заявку з таким номером і телефоном не знайдено.', { kind: 'not_found' });
    if (!normalized || !/^\d+$/.test(String(id).trim())) throw notFound;
    let booking;
    try {
      booking = await this.getBooking(String(id).trim());
    } catch (error) {
      if (error.kind === 'not_found') throw notFound;
      throw error;
    }
    if (booking.phone !== normalized) throw notFound;
    return booking;
  }

  /** Заявки, що перетинаються за датами з [checkIn, checkOut) і займають номер. */
  async findConflicts(roomId, checkIn, checkOut, ignoreId = null) {
    const bookings = await this.getBookings({ roomId });
    return bookings.filter(
      (b) =>
        String(b.id) !== String(ignoreId) &&
        stateFor(b.status).blocksRoom &&
        rangesOverlap(checkIn, checkOut, b.checkIn, b.checkOut),
    );
  }

  /**
   * Створює заявку зі статусом «Нова».
   * Повторно перевіряє дані та доступність номера на дати.
   */
  async createBooking(input, today = toISODate()) {
    const room = await this.getRoom(input.roomId);
    const result = validateBookingForm(input, room, today);
    if (!result.valid) {
      throw new ApiError('Дані форми містять помилки.', { kind: 'validation', details: result.errors });
    }
    if (!room.isActive) {
      throw new ApiError('Цей номер тимчасово недоступний для бронювання.', { kind: 'rule' });
    }
    const conflicts = await this.findConflicts(room.id, result.value.checkIn, result.value.checkOut);
    if (conflicts.length > 0) {
      throw new ApiError('На ці дати номер уже заброньовано. Оберіть інші дати або інший номер.', {
        kind: 'rule',
      });
    }
    const createdAt = new Date().toISOString();
    const record = {
      roomId: room.id,
      ...result.value,
      nights: result.nights,
      totalPrice: calculateTotal(result.nights, room.pricePerNight),
      status: 'new',
      createdAt,
      history: [{ status: 'new', at: createdAt }],
    };
    return this.#request('/bookings', { method: 'POST', body: record });
  }

  /** Змінює статус заявки за правилами патерну «Стан»; зберігає історію змін. */
  async updateBookingStatus(id, targetStatus) {
    if (!ALL_STATUSES.includes(targetStatus)) {
      throw new ApiError(`Невідомий статус «${targetStatus}».`, { kind: 'validation' });
    }
    const booking = await this.getBooking(id);
    const context = new BookingContext(booking);
    let patch;
    try {
      patch = context.changeStatus(targetStatus);
    } catch (error) {
      if (error instanceof InvalidTransitionError) {
        throw new ApiError(error.message, { kind: 'rule' });
      }
      throw error;
    }
    return this.#request(`/bookings/${encodeURIComponent(id)}`, { method: 'PATCH', body: patch });
  }
}
