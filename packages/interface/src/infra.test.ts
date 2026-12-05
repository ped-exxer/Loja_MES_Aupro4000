import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fmtNum, fmtNumAte } from './infra.ts';

test('fmtNumAte mostra o valor digitado sem arredondar nem zeros à direita', () => {
  assert.equal(fmtNumAte(52.5, 'pt'), '52,5');
  assert.equal(fmtNumAte(45, 'pt'), '45');
  assert.equal(fmtNumAte(47.25, 'pt'), '47,25');
  assert.equal(fmtNumAte(52.5, 'en'), '52.5');
  assert.equal(fmtNumAte(null, 'pt'), '—');
  assert.equal(fmtNumAte(Number.NaN, 'pt'), '—');
  // o que a tela fazia antes: 52,5 °C da receita aparecia como 53 °C
  assert.equal(fmtNum(52.5, 'pt', 0), '53');
});
