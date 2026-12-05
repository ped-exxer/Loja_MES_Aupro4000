import { test } from 'node:test';
import assert from 'node:assert/strict';
import { progressoAteMeta } from './progresso.ts';

test('aquecendo: de 25 a 45 °C, em 35 está na metade', () => {
  assert.deepEqual(progressoAteMeta(25, 25, 45), { sentido: 'aquecendo', fracao: 0 });
  assert.deepEqual(progressoAteMeta(25, 35, 45), { sentido: 'aquecendo', fracao: 0.5 });
  assert.deepEqual(progressoAteMeta(25, 45, 45), { sentido: 'aquecendo', fracao: 1 });
  // passou da meta ou esfriou abaixo da partida: limitado a 0–1
  assert.deepEqual(progressoAteMeta(25, 47, 45), { sentido: 'aquecendo', fracao: 1 });
  assert.deepEqual(progressoAteMeta(25, 24, 45), { sentido: 'aquecendo', fracao: 0 });
});

test('resfriando: de 50 a 30 °C, a barra começa vazia e enche ao esfriar', () => {
  assert.deepEqual(progressoAteMeta(50, 50, 30), { sentido: 'resfriando', fracao: 0 });
  assert.deepEqual(progressoAteMeta(50, 45, 30), { sentido: 'resfriando', fracao: 0.25 });
  assert.deepEqual(progressoAteMeta(50, 30, 30), { sentido: 'resfriando', fracao: 1 });
  assert.deepEqual(progressoAteMeta(50, 29, 30), { sentido: 'resfriando', fracao: 1 });
  assert.deepEqual(progressoAteMeta(50, 52, 30), { sentido: 'resfriando', fracao: 0 });
});

test('já na meta: a barra cheia', () => {
  assert.equal(progressoAteMeta(25, 45, 45)?.fracao, 1);
  assert.equal(progressoAteMeta(50, 30, 30)?.fracao, 1);
});

test('sem início conhecido (ou sem meta): sem progresso', () => {
  assert.equal(progressoAteMeta(null, 30, 45), null);
  assert.equal(progressoAteMeta(undefined, 30, 45), null);
  assert.equal(progressoAteMeta(25, 30, undefined), null);
  assert.equal(progressoAteMeta(Number.NaN, 30, 45), null);
});

test('meta = início: partiu na meta, sem sentido e completo', () => {
  assert.deepEqual(progressoAteMeta(45, 45, 45), { sentido: null, fracao: 1 });
  assert.deepEqual(progressoAteMeta(45.02, 45.3, 45), { sentido: null, fracao: 1 });
});
