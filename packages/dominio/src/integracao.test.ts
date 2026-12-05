import { test } from 'node:test';
import assert from 'node:assert/strict';
import { antesDaQuedaDe, decidirEmissao, passoDoAndamento } from './integracao.ts';
import { transicionar, type SituacaoOp } from './ordem-producao.ts';

test('primeira emissão de uma origem cria a OP', () => {
  assert.equal(decidirEmissao(null), 'criar');
  assert.equal(decidirEmissao(null, 7), 'criar');
});

test('repetir a emissão devolve a OP que já existe, em qualquer estado', () => {
  assert.equal(decidirEmissao({ numero: 7, final: false }), 'devolver');
  assert.equal(decidirEmissao({ numero: 7, final: true }), 'devolver'); // já terminou: não se produz de novo sem pedir
});

test('produzir de novo só cria quando a OP anterior está num estado final', () => {
  assert.equal(decidirEmissao({ numero: 7, final: true }, 7), 'criar');
  assert.equal(decidirEmissao({ numero: 7, final: false }, 7), 'ativa');
});

test('repetir o "produzir de novo" devolve a OP nova (a substituição já foi feita)', () => {
  assert.equal(decidirEmissao({ numero: 9, final: false }, 7), 'devolver');
  assert.equal(decidirEmissao({ numero: 9, final: true }, 7), 'devolver');
});

test('acompanhamento: cada estado no seu passo; os que encerram sem aprovar ficam onde pararam', () => {
  assert.equal(passoDoAndamento('na_fila'), 'fila');
  assert.equal(passoDoAndamento('enviada'), 'fila');
  assert.equal(passoDoAndamento('cancelada'), 'fila');
  assert.equal(passoDoAndamento('recusada'), 'fila');
  assert.equal(passoDoAndamento('em_producao'), 'producao');
  assert.equal(passoDoAndamento('abortada'), 'producao');
  assert.equal(passoDoAndamento('produzida'), 'inspecao');
  assert.equal(passoDoAndamento('aprovada'), 'pronto');
  assert.equal(passoDoAndamento('reprovada'), 'pronto');
});

test('acompanhamento: comunicação perdida fica na fila se a OP só estava disponível ao CLP', () => {
  const caiu = (antes: SituacaoOp) => {
    const r = transicionar(antes, 'perder_comunicacao');
    assert.ok(r.ok);
    return r.situacao;
  };
  const enviada = caiu({ estado: 'enviada' });
  const emProducao = caiu({ estado: 'em_producao' });
  assert.equal(antesDaQuedaDe(enviada), 'enviada');
  assert.equal(antesDaQuedaDe(emProducao), 'em_producao');
  assert.equal(antesDaQuedaDe({ estado: 'em_producao' }), null);
  assert.equal(passoDoAndamento('comunicacao_perdida', antesDaQuedaDe(enviada)), 'fila');
  assert.equal(passoDoAndamento('comunicacao_perdida', antesDaQuedaDe(emProducao)), 'producao');
  // MES de antes do campo: sem antesDaQueda, supõe produção (como era)
  assert.equal(passoDoAndamento('comunicacao_perdida'), 'producao');
  assert.equal(passoDoAndamento('comunicacao_perdida', null), 'producao');
});
