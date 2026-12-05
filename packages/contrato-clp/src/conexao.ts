// Conexão de fábrica com a CPU da bancada AUPRO4000 (S7-1200, PUT/GET): o padrão de uma instalação nova. O MES guarda
// a conexão da instalação na base dele e a troca na tela de Configuração; as variáveis CLP_* do ambiente (.env)
// mudam só o padrão. O driver "simulado" continua selecionável (aula sem a bancada).

export type ConexaoClp = {
  driver: 'simulado' | 's7';
  ip: string;
  rack: number;
  slot: number;
  /** DB MES (assinatura 16#4D45). */
  numeroDb: number;
  /** DB MB_Simulador (assinatura 16#5358), de onde vêm as variáveis de processo; null = sem ele. */
  numeroDbProcesso: number | null;
};

export const CONEXAO_CLP_PADRAO: ConexaoClp = {
  driver: 's7',
  ip: '10.0.100.20',
  rack: 0,
  slot: 1,
  numeroDb: 40,
  numeroDbProcesso: 41,
};

/** O padrão de antes (até 2026-12): simulado, 192.168.0.1, DB 1. Uma configuração ainda nele nunca foi mexida. */
export const CONEXAO_CLP_PADRAO_ANTIGO: ConexaoClp = {
  driver: 'simulado',
  ip: '192.168.0.1',
  rack: 0,
  slot: 1,
  numeroDb: 1,
  numeroDbProcesso: null,
};

export function ipValido(ip: unknown): ip is string {
  return typeof ip === 'string' && /^\d{1,3}(\.\d{1,3}){3}$/.test(ip) && ip.split('.').every((o) => Number(o) <= 255);
}

/**
 * O padrão desta instalação: o de fábrica, com o que vier em CLP_DRIVER, CLP_IP, CLP_RACK, CLP_SLOT, CLP_DB_MES e
 * CLP_DB_PROCESSO (`nenhum` ou `0` = sem o DB de processo). Valor vazio ou inválido fica no de fábrica.
 */
export function conexaoClpDoAmbiente(env: Record<string, string | undefined>): ConexaoClp {
  const p = CONEXAO_CLP_PADRAO;
  const texto = (nome: string) => env[nome]?.trim() || undefined;
  const inteiro = (nome: string, min: number, max: number, padrao: number) => {
    const v = texto(nome);
    const n = v === undefined ? NaN : Number(v);
    return Number.isInteger(n) && n >= min && n <= max ? n : padrao;
  };
  const driver = texto('CLP_DRIVER');
  const ip = texto('CLP_IP');
  const processo = texto('CLP_DB_PROCESSO');
  return {
    driver: driver === 's7' || driver === 'simulado' ? driver : p.driver,
    ip: ipValido(ip) ? ip : p.ip,
    rack: inteiro('CLP_RACK', 0, 7, p.rack),
    slot: inteiro('CLP_SLOT', 0, 31, p.slot),
    numeroDb: inteiro('CLP_DB_MES', 1, 59999, p.numeroDb),
    numeroDbProcesso: processo === 'nenhum' || processo === '0' ? null : inteiro('CLP_DB_PROCESSO', 1, 59999, p.numeroDbProcesso ?? 0) || null,
  };
}

const mesmaConexao = (a: ConexaoClp, b: ConexaoClp) =>
  a.driver === b.driver && a.ip === b.ip && a.rack === b.rack && a.slot === b.slot && a.numeroDb === b.numeroDb &&
  a.numeroDbProcesso === b.numeroDbProcesso;

/**
 * Migração de uma instalação que já existia: se a conexão ainda é a do padrão antigo (ninguém mexeu), devolve o
 * padrão novo; se alguém já configurou, devolve null (fica como está).
 */
export function migrarConexaoClp(atual: ConexaoClp, padrao: ConexaoClp): ConexaoClp | null {
  return mesmaConexao(atual, CONEXAO_CLP_PADRAO_ANTIGO) ? { ...padrao } : null;
}
