import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CONEXAO_CLP_PADRAO, CONEXAO_CLP_PADRAO_ANTIGO, conexaoClpDoAmbiente, ipValido, migrarConexaoClp } from './conexao.ts';

test('o padrão de fábrica é a CPU da bancada: s7, 10.0.100.20, rack 0, slot 1, DB 40 e 41', () => {
  assert.deepEqual(CONEXAO_CLP_PADRAO, { driver: 's7', ip: '10.0.100.20', rack: 0, slot: 1, numeroDb: 40, numeroDbProcesso: 41 });
  assert.deepEqual(conexaoClpDoAmbiente({}), CONEXAO_CLP_PADRAO);
});

test('as variáveis CLP_* mudam o padrão; vazias ou inválidas ficam no de fábrica', () => {
  assert.deepEqual(
    conexaoClpDoAmbiente({ CLP_DRIVER: 'simulado', CLP_IP: ' 192.168.1.10 ', CLP_RACK: '1', CLP_SLOT: '2', CLP_DB_MES: '7', CLP_DB_PROCESSO: '8' }),
    { driver: 'simulado', ip: '192.168.1.10', rack: 1, slot: 2, numeroDb: 7, numeroDbProcesso: 8 },
  );
  assert.deepEqual(
    conexaoClpDoAmbiente({ CLP_DRIVER: 'modbus', CLP_IP: '10.0.0.256', CLP_RACK: '', CLP_SLOT: 'x', CLP_DB_MES: '0', CLP_DB_PROCESSO: '1.5' }),
    CONEXAO_CLP_PADRAO,
  );
  assert.equal(conexaoClpDoAmbiente({ CLP_DB_PROCESSO: 'nenhum' }).numeroDbProcesso, null);
  assert.equal(conexaoClpDoAmbiente({ CLP_DB_PROCESSO: '0' }).numeroDbProcesso, null);
});

test('ipValido', () => {
  assert.ok(ipValido('10.0.100.20'));
  assert.ok(!ipValido('10.0.100'));
  assert.ok(!ipValido('10.0.100.300'));
  assert.ok(!ipValido(undefined));
});

test('migração: só a configuração ainda no padrão antigo vai para o novo', () => {
  assert.deepEqual(migrarConexaoClp(CONEXAO_CLP_PADRAO_ANTIGO, CONEXAO_CLP_PADRAO), CONEXAO_CLP_PADRAO);
  // alguém já mexeu: fica como está
  assert.equal(migrarConexaoClp({ ...CONEXAO_CLP_PADRAO_ANTIGO, ip: '192.168.0.5' }, CONEXAO_CLP_PADRAO), null);
  assert.equal(migrarConexaoClp({ ...CONEXAO_CLP_PADRAO_ANTIGO, driver: 's7' }, CONEXAO_CLP_PADRAO), null);
  assert.equal(migrarConexaoClp({ ...CONEXAO_CLP_PADRAO_ANTIGO, numeroDbProcesso: 2 }, CONEXAO_CLP_PADRAO), null);
  assert.equal(migrarConexaoClp(CONEXAO_CLP_PADRAO, CONEXAO_CLP_PADRAO), null);
});
