// O MES nunca fala direto com o CLP: só pelo gateway (ROTEIRO, seção 5). A Loja nem conhece o gateway.

import type { ValoresEscrita, ValoresLeitura } from '@aupro/contrato-clp';

export type Processo = { temperatura: number; nivel: number; pressao: number; vazao: number };
export type LeituraGateway = { escrita: ValoresEscrita; leitura: ValoresLeitura; processo: Processo | null };

export type ConfiguracaoGateway = {
  driver: 'simulado' | 's7';
  ip: string;
  rack: number;
  slot: number;
  numeroDb: number;
  numeroDbProcesso: number | null;
  escalaSimulador: number;
};

export class ErroGateway extends Error {
  readonly codigo: string;
  constructor(codigo: string, mensagem: string) {
    super(mensagem);
    this.codigo = codigo;
  }
}

/** Mensagens do Node que não dizem nada além do código (não valem como detalhe técnico na tela). */
const MENSAGENS_GENERICAS = new Set(['fetch failed', 'The operation was aborted due to timeout', 'This operation was aborted', '']);

/**
 * O gateway não respondeu (rede, não HTTP): o código da falha, que a tela traduz, e o detalhe técnico original só
 * quando ele diz mais que o código (o endereço que recusou, o nome que não resolveu).
 * - `gateway_tempo_esgotado`: pediu e não veio resposta no tempo-limite;
 * - `gateway_conexao_recusada`: a máquina respondeu, mas nada escuta na porta (o gateway parou ou está subindo);
 * - `gateway_inacessivel`: o endereço não resolve ou não tem rota (o contêiner do gateway não existe/parou);
 * - `gateway_sem_resposta`: outra falha de rede (conexão caiu no meio, por exemplo).
 */
export function falhaDeRede(erro: unknown): { codigo: string; tecnico: string | null } {
  const e = erro instanceof Error ? erro : null;
  const causa = (e?.cause ?? null) as (Error & { code?: unknown; errors?: unknown[] }) | null;
  // na falha de conexão o fetch do Node põe o erro do sistema em `cause` (às vezes um AggregateError, um por endereço)
  const primeiro = Array.isArray(causa?.errors) && causa.errors[0] instanceof Error ? (causa.errors[0] as Error & { code?: unknown }) : null;
  const codigoNo = String(causa?.code ?? primeiro?.code ?? (e as { code?: unknown } | null)?.code ?? '');
  const codigo =
    e?.name === 'TimeoutError' || e?.name === 'AbortError' || ['ETIMEDOUT', 'UND_ERR_CONNECT_TIMEOUT', 'UND_ERR_HEADERS_TIMEOUT'].includes(codigoNo)
      ? 'gateway_tempo_esgotado'
      : codigoNo === 'ECONNREFUSED'
        ? 'gateway_conexao_recusada'
        : ['ENOTFOUND', 'EAI_AGAIN', 'EHOSTUNREACH', 'ENETUNREACH', 'EHOSTDOWN'].includes(codigoNo)
          ? 'gateway_inacessivel'
          : 'gateway_sem_resposta';
  const tecnico = [causa?.message, primeiro?.message, e?.message, erro instanceof Error ? undefined : String(erro)]
    .find((m): m is string => typeof m === 'string' && !MENSAGENS_GENERICAS.has(m)) ?? null;
  return { codigo, tecnico };
}

/**
 * O motivo de uma falha do gateway como fica no registro e no estado da bancada: `codigo` ou `codigo: detalhe técnico`.
 * A tela traduz o código e mostra o detalhe só como complemento.
 */
export function motivoDaFalha(erro: unknown): { codigo: string; tecnico: string | null } {
  if (erro instanceof ErroGateway) return { codigo: erro.codigo, tecnico: erro.message && erro.message !== erro.codigo ? erro.message : null };
  return falhaDeRede(erro);
}

export const detalheDoMotivo = (m: { codigo: string; tecnico: string | null }): string => (m.tecnico ? `${m.codigo}: ${m.tecnico}` : m.codigo);

export type ClienteGateway = ReturnType<typeof criarClienteGateway>;

export function criarClienteGateway(base: string) {
  async function pedir<T>(metodo: string, caminho: string, corpo?: unknown, tempoMs = 3000): Promise<T> {
    let r: Response;
    try {
      r = await fetch(`${base}${caminho}`, {
        method: metodo,
        headers: corpo === undefined ? undefined : { 'content-type': 'application/json' },
        body: corpo === undefined ? undefined : JSON.stringify(corpo),
        signal: AbortSignal.timeout(tempoMs),
      });
    } catch (erro) {
      const f = falhaDeRede(erro);
      throw new ErroGateway(f.codigo, f.tecnico ?? f.codigo);
    }
    if (r.status === 204) return undefined as T;
    const dados = (await r.json().catch(() => ({}))) as { erro?: string; mensagem?: string };
    if (!r.ok) throw new ErroGateway(dados.erro ?? `http_${r.status}`, dados.mensagem ?? dados.erro ?? `HTTP ${r.status}`);
    return dados as T;
  }

  return {
    ler: () => pedir<LeituraGateway>('GET', '/leitura'),
    gravar: (escrita: ValoresEscrita) => pedir<void>('PUT', '/escrita', escrita),
    configurar: (c: ConfiguracaoGateway) => pedir<void>('PUT', '/configuracao', c),
    procurar: (c: ConfiguracaoGateway) =>
      pedir<{ mes: number | null; processo: number | null }>('POST', '/procurar-db', c, 120_000),
    falhaSimulada: (falha: string, alarme?: number) => pedir<void>('POST', '/simulador/falha', { falha, alarme }),
    saude: () =>
      pedir<{ driver: string; conectado: boolean; assinaturaOk: boolean; erro: string | null; config: ConfiguracaoGateway }>(
        'GET', '/saude', undefined, 1500,
      ),
  };
}
