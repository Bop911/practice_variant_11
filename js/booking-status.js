// Патерн GoF «Стан» (State): життєвий цикл заявки на бронювання.
//
// Учасники:
//   BookingContext   – контекст; містить запис заявки й поточний стан, делегує йому перевірку переходів;
//   BookingState     – абстрактний стан із спільною логікою переходу;
//   NewState, ConfirmedState, CheckedInState,
//   CheckedOutState, CancelledState – конкретні стани, кожен знає свої допустимі переходи.

export const STATUS = Object.freeze({
  NEW: 'new',
  CONFIRMED: 'confirmed',
  CHECKED_IN: 'checked_in',
  CHECKED_OUT: 'checked_out',
  CANCELLED: 'cancelled',
});

export class InvalidTransitionError extends Error {
  constructor(from, to) {
    super(`Перехід зі статусу «${labelOf(from)}» у статус «${labelOf(to)}» не дозволений.`);
    this.name = 'InvalidTransitionError';
    this.from = from;
    this.to = to;
  }
}

class BookingState {
  /** Код статусу, що зберігається в db.json. */
  get code() { throw new Error('Не реалізовано'); }
  /** Назва статусу для користувача. */
  get label() { throw new Error('Не реалізовано'); }
  /** Коди статусів, у які можна перейти з поточного. */
  get allowedNext() { return []; }
  /** Чи займає заявка номер на свої дати (враховується під час перевірки доступності). */
  get blocksRoom() { return false; }
  /** Назва кнопки дії для адміністратора. */
  actionLabel(target) { return ACTION_LABELS[target] ?? target; }

  get isFinal() { return this.allowedNext.length === 0; }

  canTransitionTo(targetCode) {
    return this.allowedNext.includes(targetCode);
  }

  /** Повертає наступний стан або кидає InvalidTransitionError. */
  transitionTo(targetCode) {
    if (!this.canTransitionTo(targetCode)) {
      throw new InvalidTransitionError(this.code, targetCode);
    }
    return stateFor(targetCode);
  }
}

class NewState extends BookingState {
  get code() { return STATUS.NEW; }
  get label() { return 'Нова'; }
  get allowedNext() { return [STATUS.CONFIRMED, STATUS.CANCELLED]; }
  get blocksRoom() { return true; }
}

class ConfirmedState extends BookingState {
  get code() { return STATUS.CONFIRMED; }
  get label() { return 'Підтверджена'; }
  get allowedNext() { return [STATUS.CHECKED_IN, STATUS.CANCELLED]; }
  get blocksRoom() { return true; }
}

class CheckedInState extends BookingState {
  get code() { return STATUS.CHECKED_IN; }
  get label() { return 'Гість проживає'; }
  get allowedNext() { return [STATUS.CHECKED_OUT]; }
  get blocksRoom() { return true; }
}

class CheckedOutState extends BookingState {
  get code() { return STATUS.CHECKED_OUT; }
  get label() { return 'Виселено'; }
}

class CancelledState extends BookingState {
  get code() { return STATUS.CANCELLED; }
  get label() { return 'Скасована'; }
}

const ACTION_LABELS = {
  [STATUS.CONFIRMED]: 'Підтвердити',
  [STATUS.CHECKED_IN]: 'Заселити',
  [STATUS.CHECKED_OUT]: 'Виселити',
  [STATUS.CANCELLED]: 'Скасувати',
};

const STATES = {
  [STATUS.NEW]: new NewState(),
  [STATUS.CONFIRMED]: new ConfirmedState(),
  [STATUS.CHECKED_IN]: new CheckedInState(),
  [STATUS.CHECKED_OUT]: new CheckedOutState(),
  [STATUS.CANCELLED]: new CancelledState(),
};

/** Фабрика станів: за кодом із db.json повертає об’єкт стану. */
export function stateFor(code) {
  const state = STATES[code];
  if (!state) throw new Error(`Невідомий статус заявки: «${code}»`);
  return state;
}

export function labelOf(code) {
  return STATES[code]?.label ?? String(code);
}

export function isKnownStatus(code) {
  return Object.hasOwn(STATES, code);
}

export const ALL_STATUSES = Object.freeze(Object.keys(STATES));

/** Контекст патерну: заявка, поведінка якої залежить від поточного стану. */
export class BookingContext {
  constructor(record) {
    this.record = record;
    this.state = stateFor(record.status);
  }

  get status() { return this.state.code; }
  get label() { return this.state.label; }

  /** Список доступних дій: [{ code, label, action }]. */
  availableTransitions() {
    return this.state.allowedNext.map((code) => ({
      code,
      label: stateFor(code).label,
      action: this.state.actionLabel(code),
    }));
  }

  /**
   * Виконує перехід і повертає фрагмент для PATCH-запиту:
   * { status, history }. Кидає InvalidTransitionError, якщо перехід заборонено.
   */
  changeStatus(targetCode, at = new Date().toISOString()) {
    const next = this.state.transitionTo(targetCode);
    const history = [...(this.record.history ?? []), { status: next.code, at }];
    this.state = next;
    this.record = { ...this.record, status: next.code, history };
    return { status: next.code, history };
  }
}
