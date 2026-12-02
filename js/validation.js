// Чисті функції перевірки даних і обчислень. Не залежать від DOM, тому їх легко тестувати.

export const ROOM_TYPES = Object.freeze({
  standard: 'Стандарт',
  comfort: 'Комфорт',
  family: 'Сімейний',
  suite: 'Люкс',
});

export const MAX_NIGHTS = 30;

const NAME_RE = /^\p{L}[\p{L}\s'’-]{1,59}$/u;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const ROOM_NUMBER_RE = /^[0-9A-Za-zА-Яа-яІіЇїЄє-]{1,6}$/;

/** Дата у форматі РРРР-ММ-ДД за локальним часом. */
export function toISODate(date = new Date()) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function isISODate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [y, m, d] = value.split('-').map(Number);
  const date = new Date(Date.UTC(y, m - 1, d));
  return date.getUTCFullYear() === y && date.getUTCMonth() === m - 1 && date.getUTCDate() === d;
}

export function calculateNights(checkIn, checkOut) {
  if (!isISODate(checkIn) || !isISODate(checkOut)) return 0;
  const [y1, m1, d1] = checkIn.split('-').map(Number);
  const [y2, m2, d2] = checkOut.split('-').map(Number);
  return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 86400000);
}

export function calculateTotal(nights, pricePerNight) {
  return Math.max(0, nights) * pricePerNight;
}

/** Інтервали [in, out) перетинаються, якщо один починається до завершення іншого. */
export function rangesOverlap(inA, outA, inB, outB) {
  return inA < outB && inB < outA;
}

/** Нормалізує український номер телефону до формату +380XXXXXXXXX або повертає null. */
export function normalizePhone(raw) {
  const cleaned = String(raw ?? '').replace(/[\s()-]/g, '');
  if (!/^(\+?38)?0\d{9}$/.test(cleaned)) return null;
  const national = cleaned.slice(-9);
  return `+380${national}`;
}

/**
 * Перевірка форми бронювання.
 * values: { checkIn, checkOut, guests, guestName, phone, email, comment }
 * room:   запис номера з capacity.
 */
export function validateBookingForm(values, room, today = toISODate()) {
  const errors = {};
  const name = String(values.guestName ?? '').trim();
  const comment = String(values.comment ?? '').trim();
  const email = String(values.email ?? '').trim();
  const guests = Number(values.guests);
  const phone = normalizePhone(values.phone);

  if (!room) {
    errors.room = 'Оберіть номер зі списку.';
  }
  if (!isISODate(values.checkIn)) {
    errors.checkIn = 'Вкажіть дату заїзду.';
  } else if (values.checkIn < today) {
    errors.checkIn = 'Дата заїзду не може бути в минулому.';
  }
  if (!isISODate(values.checkOut)) {
    errors.checkOut = 'Вкажіть дату виїзду.';
  }
  const nights = calculateNights(values.checkIn, values.checkOut);
  if (!errors.checkIn && !errors.checkOut) {
    if (nights < 1) {
      errors.checkOut = 'Дата виїзду має бути пізніше за дату заїзду.';
    } else if (nights > MAX_NIGHTS) {
      errors.checkOut = `Максимальний термін проживання — ${MAX_NIGHTS} діб.`;
    }
  }
  if (!Number.isInteger(guests) || guests < 1) {
    errors.guests = 'Кількість гостей — ціле число, не менше 1.';
  } else if (room && guests > room.capacity) {
    errors.guests = `Максимальна кількість гостей для цього номера — ${room.capacity}.`;
  }
  if (!NAME_RE.test(name)) {
    errors.guestName = 'Вкажіть ім’я та прізвище (від 2 до 60 літер).';
  }
  if (!phone) {
    errors.phone = 'Вкажіть телефон у форматі +380501234567 або 0501234567.';
  }
  if (email && !EMAIL_RE.test(email)) {
    errors.email = 'Адреса електронної пошти має неправильний формат.';
  }
  if (comment.length > 300) {
    errors.comment = 'Коментар не може бути довшим за 300 символів.';
  }

  const valid = Object.keys(errors).length === 0;
  return {
    valid,
    errors,
    nights: valid ? nights : 0,
    value: valid
      ? { checkIn: values.checkIn, checkOut: values.checkOut, guests, guestName: name, phone, email, comment }
      : null,
  };
}

/**
 * Перевірка форми номера (адміністратор).
 * Правило: ціна за добу — додатне ціле число; місткість — ціле від 1 до 10.
 */
export function validateRoomForm(values) {
  const errors = {};
  const number = String(values.number ?? '').trim();
  const price = Number(values.pricePerNight);
  const capacity = Number(values.capacity);
  const floor = Number(values.floor);
  const description = String(values.description ?? '').trim();

  if (!ROOM_NUMBER_RE.test(number)) {
    errors.number = 'Номер кімнати — від 1 до 6 символів (літери, цифри, дефіс).';
  }
  if (!Object.hasOwn(ROOM_TYPES, values.type)) {
    errors.type = 'Оберіть категорію номера.';
  }
  if (!Number.isInteger(capacity) || capacity < 1 || capacity > 10) {
    errors.capacity = 'Місткість — ціле число від 1 до 10.';
  }
  if (!Number.isInteger(price) || price < 1 || price > 100000) {
    errors.pricePerNight = 'Ціна за добу — додатне ціле число (від 1 до 100 000 грн).';
  }
  if (!Number.isInteger(floor) || floor < 0 || floor > 50) {
    errors.floor = 'Поверх — ціле число від 0 до 50.';
  }
  if (description.length > 300) {
    errors.description = 'Опис не може бути довшим за 300 символів.';
  }

  const amenities = String(values.amenities ?? '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);

  const valid = Object.keys(errors).length === 0;
  return {
    valid,
    errors,
    value: valid
      ? {
          number,
          type: values.type,
          capacity,
          pricePerNight: price,
          floor,
          description,
          amenities,
          isActive: Boolean(values.isActive),
        }
      : null,
  };
}
