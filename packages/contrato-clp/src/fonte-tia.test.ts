import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fonteDbTia, variaveisDb } from './fonte-tia.ts';
import { TAMANHO_DB } from './layout.ts';

test('as variáveis em sequência caem exatamente nos deslocamentos do contrato', () => {
  // No TIA, um DB sem acesso otimizado coloca as variáveis uma depois da outra (Word, Int, DInt e Real em
  // endereço par). Somando os tamanhos em ordem, cada variável tem que cair no byte declarado.
  let pos = 0;
  for (const v of variaveisDb()) {
    assert.equal(v.byte, pos, `${v.nome} deveria estar no byte ${pos}`);
    assert.equal(v.byte % 2, 0, `${v.nome} em endereço ímpar`);
    pos += v.tamanho;
  }
  assert.equal(pos, TAMANHO_DB);
});

test('a fonte declara o DB sem acesso otimizado, retentivo e com a assinatura', () => {
  const fonte = fonteDbTia();
  assert.match(fonte, /S7_Optimized_Access := 'FALSE'/);
  // retentivo, o DB inteiro (eco e fim da OP sobrevivem à queda de energia): num DB sem acesso otimizado a
  // retenção é do bloco, e o TIA a exporta sem atributo (só o não retentivo leva NON_RETAIN)
  assert.doesNotMatch(fonte, /^\s*NON_RETAIN/m);
  assert.match(fonte, /VERSION : 0\.2\r\n   STRUCT/);
  assert.match(fonte, /Assinatura := 16#4D45;/);
  assert.match(fonte, /AssinaturaValor := 4000\.75;/);
  assert.match(fonte, /Reservado1 : Array\[0\.\.3\] of Word;/); // bytes 24–31
  assert.match(fonte, /OpConcluida : DInt;/);
  assert.match(fonte, /TemperaturaTq02 : Real;   \/\/ byte 82 \(escrita do CLP\)/);
  assert.match(fonte, /TemperaturaReservatorio : Real;   \/\/ byte 86 \(escrita do CLP\)/);
  assert.match(fonte, /Reservado2 : Array\[0\.\.2\] of Word;   \/\/ byte 90 \(escrita do CLP\)/); // 90–95
  assert.match(fonte, /Assinatura : Word;   \/\/ byte 96 \(assinatura\)/);
});
