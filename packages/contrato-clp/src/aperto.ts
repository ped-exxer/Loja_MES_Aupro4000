// Aperto de mão do pedido disponível (ROTEIRO, seção 6.4), sem bytes nem rede.
// O MES deixa um pedido disponível com um SeqPedido novo; o CLP, quando pega o pedido para produzir,
// copia SeqPedido para EcoSeq (cópia e eco no mesmo ciclo do CLP). O MES pode trocar o pedido antes do eco.
//
// Ordem das chamadas (uma conexão só, pedidos em série no gateway):
//   disponibilizar → grava no CLP → escritaConfirmada → leituras seguintes → aoLerEco
//
// Regra de ouro: uma OP que o CLP diz ter (OpExecucao) ou ter terminado (OpConcluida) foi pega por ele. Ela nunca
// volta à fila nem fica disponível de novo (seria produzida duas vezes), mesmo que o eco dela já tenha sido
// sobrescrito por outro.

import { proximoWord } from './codec.ts';
import { RESULTADO_ACEITO } from './codigos.ts';
import { NENHUM_PEDIDO } from './layout.ts';

export type Envio = {
  seq: number;
  numeroOp: number;
  /** A gravação no CLP foi confirmada. */
  gravado: boolean;
};

export type EstadoAperto = {
  /** Último SeqPedido gerado pelo MES. */
  ultimoSeq: number;
  /** Envios ainda sem desfecho, do mais antigo ao mais novo. */
  semEco: Envio[];
};

export type EventoAperto =
  /** O CLP pegou esta OP para produzir. */
  | { tipo: 'recebida'; numeroOp: number }
  /** O CLP pegou esta OP e recusou (Resultado > 0). */
  | { tipo: 'recusada'; numeroOp: number; resultado: number }
  /** A OP foi trocada antes de o CLP pegá-la: volta para a fila. */
  | { tipo: 'retirada'; numeroOp: number };

/** As OPs que o CLP diz ter, lidas do DB: a em produção e a última que terminou (0 = nenhuma). */
export type OpsDoClp = { opExecucao: number; opConcluida: number };

const NENHUMA_OP: OpsDoClp = { opExecucao: NENHUM_PEDIDO, opConcluida: NENHUM_PEDIDO };

/** O CLP já pegou esta OP: está produzindo ou foi a última que ele terminou. */
export function clpJaPegou(numeroOp: number, clp: OpsDoClp): boolean {
  return numeroOp !== NENHUM_PEDIDO && (numeroOp === clp.opExecucao || numeroOp === clp.opConcluida);
}

/**
 * SeqPedido seguinte. Pula o 0: o EcoSeq de um DB recém-carregado (ou zerado) é 0, e ele nunca pode parecer o eco
 * de um pedido de verdade.
 */
export function proximoSeq(seq: number): number {
  const n = proximoWord(seq);
  return n === 0 ? proximoWord(n) : n;
}

/**
 * Estado ao (re)conectar, a partir da própria área de escrita lida do CLP:
 * se SeqPedido ≠ EcoSeq, aquele pedido ainda está esperando o CLP.
 */
export function apertoAoConectar(seqPedido: number, numeroOp: number, ecoSeq: number): EstadoAperto {
  return {
    ultimoSeq: seqPedido,
    semEco: seqPedido !== ecoSeq ? [{ seq: seqPedido, numeroOp, gravado: true }] : [],
  };
}

/** OP disponível agora (a mais nova sem desfecho), ou NENHUM_PEDIDO. */
export function pedidoDisponivel(estado: EstadoAperto): number {
  return estado.semEco.at(-1)?.numeroOp ?? NENHUM_PEDIDO;
}

/**
 * Deixa `numeroOp` disponível (ou NENHUM_PEDIDO, para retirar o que estava).
 * Devolve o SeqPedido a gravar junto com o pedido, num único envio.
 */
export function disponibilizar(estado: EstadoAperto, numeroOp: number): { estado: EstadoAperto; seqPedido: number } {
  const seqPedido = proximoSeq(estado.ultimoSeq);
  return {
    estado: { ultimoSeq: seqPedido, semEco: [...estado.semEco, { seq: seqPedido, numeroOp, gravado: false }] },
    seqPedido,
  };
}

/** O CLP confirmou a gravação do envio com este SeqPedido. */
export function escritaConfirmada(estado: EstadoAperto, seqPedido: number): EstadoAperto {
  return { ...estado, semEco: estado.semEco.map((e) => (e.seq === seqPedido ? { ...e, gravado: true } : e)) };
}

/** A gravação falhou: o envio nunca chegou ao CLP. */
export function escritaFalhou(estado: EstadoAperto, seqPedido: number): { estado: EstadoAperto; eventos: EventoAperto[] } {
  const envio = estado.semEco.find((e) => e.seq === seqPedido);
  const eventos: EventoAperto[] =
    envio && envio.numeroOp !== NENHUM_PEDIDO ? [{ tipo: 'retirada', numeroOp: envio.numeroOp }] : [];
  return { estado: { ...estado, semEco: estado.semEco.filter((e) => e.seq !== seqPedido) }, eventos };
}

/** Envios que o CLP não pegou pelo eco: voltam à fila, salvo se o CLP diz ter a OP (pegou num envio anterior). */
const semEcoDesfecho = (envios: Envio[], clp: OpsDoClp): EventoAperto[] =>
  envios
    .filter((e) => e.numeroOp !== NENHUM_PEDIDO)
    .map((e) => ({ tipo: clpJaPegou(e.numeroOp, clp) ? 'recebida' : 'retirada', numeroOp: e.numeroOp }));

/**
 * Trata uma leitura do CLP feita depois das escritas já confirmadas.
 * - Eco de um envio: ele foi pego; os anteriores a ele nunca foram (viram "retirada").
 * - Envio sem eco, coberto por outro mais novo já gravado: os valores dele sumiram do DB, o CLP não o pega
 *   mais (viram "retirada").
 * - Em todos os casos, envio cuja OP o CLP diz ter (`clp`) foi pego, não retirado: vira "recebida" e sai da lista
 *   (o eco dele pode ter sido sobrescrito pelo de outro pedido enquanto o MES não lia).
 */
export function aoLerEco(
  estado: EstadoAperto,
  ecoSeq: number,
  resultado: number,
  clp: OpsDoClp = NENHUMA_OP,
): { estado: EstadoAperto; eventos: EventoAperto[] } {
  let semEco = estado.semEco;
  const eventos: EventoAperto[] = [];

  const i = semEco.findIndex((e) => e.seq === ecoSeq);
  if (i >= 0) {
    eventos.push(...semEcoDesfecho(semEco.slice(0, i), clp));
    const pego = semEco[i];
    if (pego.numeroOp !== NENHUM_PEDIDO) {
      eventos.push(
        resultado === RESULTADO_ACEITO
          ? { tipo: 'recebida', numeroOp: pego.numeroOp }
          : { tipo: 'recusada', numeroOp: pego.numeroOp, resultado },
      );
    }
    semEco = semEco.slice(i + 1);
  }

  const ultimoGravado = semEco.findLastIndex((e) => e.gravado);
  if (ultimoGravado > 0) {
    eventos.push(...semEcoDesfecho(semEco.slice(0, ultimoGravado), clp));
    semEco = semEco.slice(ultimoGravado);
  }

  // ainda disponível, mas o CLP já tem a OP (pegou num SeqPedido anterior): não pode ficar disponível de novo
  const jaPegos = semEco.filter((e) => clpJaPegou(e.numeroOp, clp));
  if (jaPegos.length > 0) {
    eventos.push(...jaPegos.map((e) => ({ tipo: 'recebida' as const, numeroOp: e.numeroOp })));
    semEco = semEco.filter((e) => !clpJaPegou(e.numeroOp, clp));
  }

  return { estado: { ultimoSeq: estado.ultimoSeq, semEco }, eventos };
}

/** O que o MES lê do DB para se reconciliar: a própria área de escrita e o que o CLP escreveu. */
export type LeituraAperto = OpsDoClp & {
  seqPedido: number;
  numeroOp: number;
  ecoSeq: number;
  resultado: number;
};

/**
 * Ao (re)conectar, sem memória do que foi enviado (o MES subiu, a gravação falhou, a comunicação voltou): acerta as
 * OPs que o MES dá como "enviadas" com o DB.
 * - O CLP diz ter a OP (OpExecucao ou OpConcluida): ela foi pega ("recebida"; se já terminou, a conclusão vem da
 *   leitura de OpConcluida). Nunca volta à fila.
 * - É a OP do pedido no DB: com SeqPedido = EcoSeq, o CLP pegou (recebida ou recusada, pelo Resultado); senão,
 *   continua disponível.
 * - Outra OP: os valores dela sumiram do DB e o CLP não diz tê-la: volta à fila ("retirada").
 * Se o pedido ainda disponível no DB é de uma OP que o CLP já tem, ele não conta como disponível
 * (`pedidoVelhoNoClp` manda gravar outro, com SeqPedido novo).
 */
export function reconciliarAperto(l: LeituraAperto, enviadas: number[]): { estado: EstadoAperto; eventos: EventoAperto[] } {
  const base = apertoAoConectar(l.seqPedido, l.numeroOp, l.ecoSeq);
  const estado = { ...base, semEco: base.semEco.filter((e) => !clpJaPegou(e.numeroOp, l)) };
  const eventos: EventoAperto[] = [];
  for (const n of enviadas) {
    if (n === NENHUM_PEDIDO) continue;
    if (clpJaPegou(n, l)) eventos.push({ tipo: 'recebida', numeroOp: n });
    else if (n !== l.numeroOp) eventos.push({ tipo: 'retirada', numeroOp: n });
    else if (l.seqPedido === l.ecoSeq) {
      eventos.push(
        l.resultado === RESULTADO_ACEITO
          ? { tipo: 'recebida', numeroOp: n }
          : { tipo: 'recusada', numeroOp: n, resultado: l.resultado },
      );
    }
  }
  return { estado, eventos };
}

/**
 * O DB ainda tem um pedido esperando o CLP (SeqPedido ≠ EcoSeq) que não é o que o MES quer disponível (o CLP já
 * tem aquela OP): o MES tem que gravar o próximo com um SeqPedido novo, e não só trocar os valores do mesmo.
 */
export function pedidoVelhoNoClp(estado: EstadoAperto, seqPedido: number, numeroOp: number, ecoSeq: number): boolean {
  return seqPedido !== ecoSeq && numeroOp !== NENHUM_PEDIDO && numeroOp !== pedidoDisponivel(estado);
}
