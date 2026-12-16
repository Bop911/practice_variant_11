import test from 'node:test';
import assert from 'node:assert/strict';
import { BookingContext, InvalidTransitionError, STATUS, stateFor, ALL_STATUSES } from '../js/booking-status.js';

const record = (status) => ({ id: 1, status, history: [{ status: 'new', at: '2026-12-01T10:00:00.000Z' }] });

test('Стан: повний допустимий ланцюжок new → confirmed → checked_in → checked_out', () => {
  const ctx = new BookingContext(record(STATUS.NEW));
  ctx.changeStatus(STATUS.CONFIRMED, '2026-12-01T11:00:00.000Z');
  ctx.changeStatus(STATUS.CHECKED_IN, '2026-12-05T14:00:00.000Z');
  const patch = ctx.changeStatus(STATUS.CHECKED_OUT, '2026-12-08T11:00:00.000Z');
  assert.equal(patch.status, 'checked_out');
  assert.deepEqual(patch.history.map((h) => h.status), ['new', 'confirmed', 'checked_in', 'checked_out']);
  assert.equal(ctx.state.isFinal, true);
});

test('Стан: скасування можливе з new і confirmed', () => {
  for (const from of [STATUS.NEW, STATUS.CONFIRMED]) {
    const ctx = new BookingContext(record(from));
    assert.equal(ctx.changeStatus(STATUS.CANCELLED).status, 'cancelled');
  }
});

test('Стан (негативний): заборонені переходи кидають InvalidTransitionError', () => {
  const forbidden = [
    [STATUS.NEW, STATUS.CHECKED_IN],
    [STATUS.NEW, STATUS.CHECKED_OUT],
    [STATUS.CONFIRMED, STATUS.NEW],
    [STATUS.CHECKED_IN, STATUS.CANCELLED],
    [STATUS.CHECKED_OUT, STATUS.NEW],
    [STATUS.CANCELLED, STATUS.CONFIRMED],
  ];
  for (const [from, to] of forbidden) {
    const ctx = new BookingContext(record(from));
    assert.throws(() => ctx.changeStatus(to), InvalidTransitionError, `${from} → ${to}`);
    assert.equal(ctx.status, from, 'стан не змінюється після відмови');
  }
});

test('Стан (граничний): невідомий статус у записі', () => {
  assert.throws(() => new BookingContext(record('archived')), /Невідомий статус/);
});

test('Стан: доступні дії відповідають поточному стану', () => {
  const actions = (s) => new BookingContext(record(s)).availableTransitions().map((t) => t.code);
  assert.deepEqual(actions('new'), ['confirmed', 'cancelled']);
  assert.deepEqual(actions('checked_in'), ['checked_out']);
  assert.deepEqual(actions('cancelled'), []);
});

test('Стан: лише активні заявки блокують номер', () => {
  const blocking = ALL_STATUSES.filter((s) => stateFor(s).blocksRoom);
  assert.deepEqual(blocking, ['new', 'confirmed', 'checked_in']);
});
