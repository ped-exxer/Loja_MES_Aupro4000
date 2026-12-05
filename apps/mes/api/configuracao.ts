// Configuração da bancada (uma linha só: um MES por bancada) e início da aula. Fica na base do MES.
// A conexão de fábrica com o CLP (e as variáveis CLP_* que a mudam) é do contrato: CONEXAO_CLP_PADRAO.

import { CONEXAO_CLP_PADRAO, ipValido, migrarConexaoClp, type ConexaoClp } from '@aupro/contrato-clp';
import { executar, linhas, type Banco } from '@aupro/servidor';
import type { ConfiguracaoGateway } from './cliente-gateway.ts';

/** Versão dos padrões já aplicada à linha da configuração (1 = conexão com a CPU da bancada, 2026-12). */
const VERSAO_PADROES = 1;

export const TABELAS_CONFIGURACAO = [
  `CREATE TABLE IF NOT EXISTS configuracao (
    id TINYINT PRIMARY KEY,
    driver VARCHAR(16) NOT NULL DEFAULT '${CONEXAO_CLP_PADRAO.driver}',
    ip VARCHAR(64) NOT NULL DEFAULT '${CONEXAO_CLP_PADRAO.ip}',
    rack INT NOT NULL DEFAULT ${CONEXAO_CLP_PADRAO.rack},
    slot INT NOT NULL DEFAULT ${CONEXAO_CLP_PADRAO.slot},
    numero_db INT NOT NULL DEFAULT ${CONEXAO_CLP_PADRAO.numeroDb},
    numero_db_processo INT NULL,
    escala_simulador DOUBLE NOT NULL DEFAULT 20,
    margem_prazo_min INT NOT NULL DEFAULT 5,
    inspecao_automatica TINYINT NOT NULL DEFAULT 0, -- sem uso: a inspeção é sempre automática
    inicio_aula DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    padroes_versao INT NOT NULL DEFAULT 0
  )`,
];

/** Escala do simulador e margem de prazo de uma instalação nova. */
export const PADRAO_SIMULADOR_E_PRAZO = { escalaSimulador: 20, margemPrazoMin: 5 };

/**
 * Cria a linha da configuração com a conexão padrão (instalação nova) ou migra a que já existe: a que ainda está
 * no padrão antigo (simulado, 192.168.0.1, DB 1: ninguém mexeu) passa para o padrão novo, uma vez só; a que alguém
 * já configurou fica como está. Pode rodar a cada partida.
 */
export async function prepararConfiguracao(banco: Banco, padrao: ConexaoClp): Promise<'criada' | 'migrada' | 'mantida'> {
  const [{ existe }] = await linhas<{ existe: number }>(
    banco,
    "SELECT COUNT(*) AS existe FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'configuracao' AND COLUMN_NAME = 'padroes_versao'",
  );
  if (Number(existe) === 0) await executar(banco, 'ALTER TABLE configuracao ADD COLUMN padroes_versao INT NOT NULL DEFAULT 0');
  const criada = await executar(
    banco,
    `INSERT IGNORE INTO configuracao (id, driver, ip, rack, slot, numero_db, numero_db_processo, padroes_versao)
       VALUES (1, ?, ?, ?, ?, ?, ?, ?)`,
    [padrao.driver, padrao.ip, padrao.rack, padrao.slot, padrao.numeroDb, padrao.numeroDbProcesso, VERSAO_PADROES],
  );
  if (criada.affectedRows > 0) return 'criada';
  const [l] = await linhas<LinhaConfiguracao & { padroes_versao: number }>(banco, 'SELECT * FROM configuracao WHERE id = 1');
  if (l.padroes_versao >= VERSAO_PADROES) return 'mantida';
  const nova = migrarConexaoClp(conexaoDe(l), padrao);
  if (nova) {
    await executar(
      banco,
      `UPDATE configuracao SET driver = ?, ip = ?, rack = ?, slot = ?, numero_db = ?, numero_db_processo = ?, padroes_versao = ?
         WHERE id = 1 AND padroes_versao < ?`,
      [nova.driver, nova.ip, nova.rack, nova.slot, nova.numeroDb, nova.numeroDbProcesso, VERSAO_PADROES, VERSAO_PADROES],
    );
  } else {
    await executar(banco, 'UPDATE configuracao SET padroes_versao = ? WHERE id = 1', [VERSAO_PADROES]);
  }
  return nova ? 'migrada' : 'mantida';
}

const conexaoDe = (l: LinhaConfiguracao): ConexaoClp => ({
  driver: l.driver, ip: l.ip, rack: l.rack, slot: l.slot, numeroDb: l.numero_db, numeroDbProcesso: l.numero_db_processo,
});

export type Configuracao = ConfiguracaoGateway & {
  margemPrazoMin: number;
  inicioAula: number;
};

type LinhaConfiguracao = {
  driver: 'simulado' | 's7';
  ip: string;
  rack: number;
  slot: number;
  numero_db: number;
  numero_db_processo: number | null;
  escala_simulador: number;
  margem_prazo_min: number;
  inicio_aula: Date;
};

export async function lerConfiguracao(banco: Banco): Promise<Configuracao> {
  const [l] = await linhas<LinhaConfiguracao>(banco, 'SELECT * FROM configuracao WHERE id = 1');
  return {
    driver: l.driver,
    ip: l.ip,
    rack: l.rack,
    slot: l.slot,
    numeroDb: l.numero_db,
    numeroDbProcesso: l.numero_db_processo,
    escalaSimulador: l.escala_simulador,
    margemPrazoMin: l.margem_prazo_min,
    inicioAula: l.inicio_aula.getTime(),
  };
}

export type ErroConfiguracao = { campo: string; codigo: 'invalido' };

/** Valida e normaliza o que veio da tela de Configuração. */
export function validarConfiguracao(c: Partial<Record<keyof Configuracao, unknown>>): { ok: true; valor: Omit<Configuracao, 'inicioAula'> } | { ok: false; erros: ErroConfiguracao[] } {
  const erros: ErroConfiguracao[] = [];
  const inteiro = (campo: string, v: unknown, min: number, max: number) => {
    if (typeof v !== 'number' || !Number.isInteger(v) || v < min || v > max) erros.push({ campo, codigo: 'invalido' });
  };
  if (c.driver !== 'simulado' && c.driver !== 's7') erros.push({ campo: 'driver', codigo: 'invalido' });
  if (!ipValido(c.ip)) erros.push({ campo: 'ip', codigo: 'invalido' });
  inteiro('rack', c.rack, 0, 7);
  inteiro('slot', c.slot, 0, 31);
  inteiro('numeroDb', c.numeroDb, 1, 59999);
  if (c.numeroDbProcesso !== null) inteiro('numeroDbProcesso', c.numeroDbProcesso, 1, 59999);
  if (typeof c.escalaSimulador !== 'number' || !(c.escalaSimulador >= 1 && c.escalaSimulador <= 1000)) {
    erros.push({ campo: 'escalaSimulador', codigo: 'invalido' });
  }
  inteiro('margemPrazoMin', c.margemPrazoMin, 0, 24 * 60);
  if (erros.length > 0) return { ok: false, erros };
  // só os campos da configuração: o que mais vier no corpo é ignorado
  const v = c as Omit<Configuracao, 'inicioAula'>;
  return {
    ok: true,
    valor: {
      driver: v.driver, ip: v.ip, rack: v.rack, slot: v.slot, numeroDb: v.numeroDb, numeroDbProcesso: v.numeroDbProcesso,
      escalaSimulador: v.escalaSimulador, margemPrazoMin: v.margemPrazoMin,
    },
  };
}

export async function salvarConfiguracao(banco: Banco, c: Omit<Configuracao, 'inicioAula'>): Promise<void> {
  await executar(
    banco,
    `UPDATE configuracao SET driver = ?, ip = ?, rack = ?, slot = ?, numero_db = ?, numero_db_processo = ?,
       escala_simulador = ?, margem_prazo_min = ? WHERE id = 1`,
    [c.driver, c.ip, c.rack, c.slot, c.numeroDb, c.numeroDbProcesso, c.escalaSimulador, c.margemPrazoMin],
  );
}

export async function marcarInicioAula(banco: Banco): Promise<void> {
  await executar(banco, 'UPDATE configuracao SET inicio_aula = CURRENT_TIMESTAMP(3) WHERE id = 1');
}

export function paraGateway(c: Configuracao | Omit<Configuracao, 'inicioAula'>): ConfiguracaoGateway {
  return {
    driver: c.driver, ip: c.ip, rack: c.rack, slot: c.slot, numeroDb: c.numeroDb,
    numeroDbProcesso: c.numeroDbProcesso, escalaSimulador: c.escalaSimulador,
  };
}

/** Quantas vezes o tempo corre mais rápido que na bancada (só no simulado). */
export function escalaEfetiva(c: Configuracao): number {
  return c.driver === 'simulado' ? c.escalaSimulador : 1;
}
