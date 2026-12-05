// Administração do MES (professor): configuração da bancada (ao salvar na bancada, procura os DBs), procurar o DB, falhas do simulador, reiniciar o MES.
// "Reiniciar a aula" inteira é da Loja: ela apaga os dados dela e chama o reiniciar daqui (o MES não chama a Loja).

import type { FastifyInstance } from 'fastify';
import type { ConexaoClp } from '@aupro/contrato-clp';
import { objeto, type Banco } from '@aupro/servidor';
import { ErroGateway, type ClienteGateway, type ConfiguracaoGateway } from './cliente-gateway.ts';
import {
  PADRAO_SIMULADOR_E_PRAZO,
  lerConfiguracao,
  marcarInicioAula,
  paraGateway,
  salvarConfiguracao,
  validarConfiguracao,
  type Configuracao,
} from './configuracao.ts';
import type { TempoReal } from '@aupro/servidor';

/**
 * Resultado da procura dos DBs ao salvar: `null` no simulador (não procura). `erro`: `db_nao_encontrado` (a CPU
 * respondeu, mas nenhum DB tem a assinatura do DB MES) ou `sem_conexao` (a CPU ou o gateway não responderam).
 */
export type ProcuraAoSalvar = {
  mes: number | null;
  processo: number | null;
  erro: null | 'db_nao_encontrado' | 'sem_conexao';
  mensagem?: string;
} | null;

/**
 * Na bancada (s7), troca os números dos DBs pelos achados pela assinatura. O que não for achado fica como veio (o que
 * já estava configurado): a falha da procura nunca impede salvar o resto.
 */
export async function procurarDbsAoSalvar(
  valor: Omit<Configuracao, 'inicioAula'>,
  procurar: (c: ConfiguracaoGateway) => Promise<{ mes: number | null; processo: number | null }>,
): Promise<{ valor: Omit<Configuracao, 'inicioAula'>; procura: ProcuraAoSalvar }> {
  if (valor.driver !== 's7') return { valor, procura: null };
  let achados: { mes: number | null; processo: number | null };
  try {
    achados = await procurar(paraGateway(valor));
  } catch (erro) {
    return { valor, procura: { mes: null, processo: null, erro: 'sem_conexao', mensagem: erro instanceof Error ? erro.message : String(erro) } };
  }
  const novo = {
    ...valor,
    numeroDb: achados.mes ?? valor.numeroDb,
    numeroDbProcesso: achados.processo ?? valor.numeroDbProcesso,
  };
  return { valor: novo, procura: { mes: achados.mes, processo: achados.processo, erro: achados.mes === null ? 'db_nao_encontrado' : null } };
}

/** Configuração lida do banco, guardada em memória (o despacho pede a cada ciclo). */
export function criarLeitorConfiguracao(banco: Banco) {
  let cache: Configuracao | null = null;
  return {
    ler: async () => (cache ??= await lerConfiguracao(banco)),
    invalidar: () => {
      cache = null;
    },
  };
}

export function registrarRotasAdministracao(
  app: FastifyInstance,
  p: {
    banco: Banco;
    gateway: ClienteGateway;
    tempoReal: TempoReal;
    configuracao: ReturnType<typeof criarLeitorConfiguracao>;
    /** Conexão padrão com o CLP desta instalação (a de fábrica, ou a das variáveis CLP_*). */
    conexaoPadrao: ConexaoClp;
    reiniciar: () => Promise<void>;
    /**
     * Manda a configuração nova ao gateway e faz o despacho reconciliar com o CLP que está do outro lado agora.
     * Fora do ciclo do despacho (um por vez): senão um ciclo leria de um CLP e escreveria no outro.
     */
    aplicarNoGateway: (c: Omit<Configuracao, 'inicioAula'>) => Promise<void>;
  },
): void {
  app.get('/api/admin/configuracao', async () => p.configuracao.ler());

  /** O padrão da instalação, para o "Restaurar o padrão" da tela (não grava nada). */
  app.get('/api/admin/configuracao/padrao', async () => ({ ...p.conexaoPadrao, ...PADRAO_SIMULADOR_E_PRAZO }));

  /**
   * Salva a configuração. Na bancada (s7), procura antes os DBs pela assinatura e grava os números achados; se não
   * achar o DB MES (ou a CPU não responder), salva o resto com os números que vieram e devolve o motivo em `procura`.
   */
  app.put('/api/admin/configuracao', async (req, reply) => {
    const v = validarConfiguracao(objeto(req.body));
    if (!v.ok) return reply.code(422).send({ erro: 'configuracao_invalida', erros: v.erros });
    const { valor, procura } = await procurarDbsAoSalvar(v.valor, (c) => p.gateway.procurar(c));
    await salvarConfiguracao(p.banco, valor);
    p.configuracao.invalidar();
    await p.aplicarNoGateway(valor); // se o gateway estiver fora, o despacho reenvia quando ele voltar
    p.tempoReal.publicar('configuracao', {});
    return { ok: true, configuracao: valor, procura };
  });

  /** Procura os DBs MES e MB_Simulador pela assinatura, com a configuração da tela (ainda não salva). */
  app.post('/api/admin/procurar-db', async (req, reply) => {
    const atual = await p.configuracao.ler();
    const v = validarConfiguracao({ ...atual, ...objeto(req.body) });
    if (!v.ok) return reply.code(422).send({ erro: 'configuracao_invalida', erros: v.erros });
    try {
      return await p.gateway.procurar(paraGateway(v.valor));
    } catch (erro) {
      return reply.code(502).send({
        erro: erro instanceof ErroGateway ? erro.codigo : 'gateway', mensagem: erro instanceof Error ? erro.message : String(erro),
      });
    }
  });

  app.get('/api/admin/gateway', async (_req, reply) => {
    try {
      return await p.gateway.saude();
    } catch (erro) {
      return reply.code(502).send({ erro: 'gateway_inacessivel', mensagem: String(erro) });
    }
  });

  /**
   * Falhas do simulador para a aula: `nenhuma`, `congelar`, `abortar` ou `alarme` (um intertravamento; `alarme` =
   * código da tabela ALARME do contrato do CLP, padrão PSH-103).
   */
  app.post('/api/admin/simulador/falha', async (req, reply) => {
    const { falha, alarme } = objeto(req.body);
    try {
      await p.gateway.falhaSimulada(String(falha), typeof alarme === 'number' ? alarme : undefined);
      return { ok: true };
    } catch (erro) {
      const codigo = erro instanceof ErroGateway ? erro.codigo : 'gateway';
      // falha ou código de alarme que não existe: 400; driver que não é o simulado (ou gateway fora): 409
      return reply.code(codigo === 'pedido_invalido' ? 400 : 409).send({ erro: codigo });
    }
  });

  app.post('/api/admin/reiniciar', async () => {
    await p.reiniciar();
    await marcarInicioAula(p.banco);
    p.configuracao.invalidar();
    p.tempoReal.publicar('reiniciado', {});
    return { ok: true };
  });
}
