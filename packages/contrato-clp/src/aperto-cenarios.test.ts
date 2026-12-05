// Cenários do aperto de mão em sequências de leituras (ROTEIRO 6.4), com um CLP e um MES de mentira que seguem o
// que o programa do CLP (docs/programa-clp.md) e o despacho (apps/mes/api/despacho.ts) fazem. A regra que vale em
// todos: nenhuma OP é produzida duas vezes, nenhuma fica presa e a comunicação perdida nunca conclui uma OP.

import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  aoLerEco,
  disponibilizar,
  escritaConfirmada,
  pedidoDisponivel,
  pedidoVelhoNoClp,
  reconciliarAperto,
  type EstadoAperto,
  type EventoAperto,
} from './aperto.ts';
import { RESULTADO_ACEITO } from './codigos.ts';
import { NENHUM_PEDIDO } from './layout.ts';

type EstadoOp = 'na_fila' | 'enviada' | 'em_producao' | 'produzida' | 'recusada';

/** O CLP: pega o pedido quando livre (cópia e eco no mesmo ciclo), produz e publica a OP concluída. */
class Clp {
  // área de escrita do MES no DB
  seqPedido = 10;
  numeroOp = NENHUM_PEDIDO;
  // área do CLP
  ecoSeq = 10;
  resultado = RESULTADO_ACEITO;
  opExecucao = NENHUM_PEDIDO;
  opConcluida = NENHUM_PEDIDO;
  produzidas: number[] = [];

  pegar(): void {
    if (this.opExecucao !== NENHUM_PEDIDO || this.seqPedido === this.ecoSeq || this.numeroOp === NENHUM_PEDIDO) return;
    this.resultado = RESULTADO_ACEITO;
    this.opExecucao = this.numeroOp;
    this.ecoSeq = this.seqPedido;
    this.produzidas.push(this.numeroOp);
  }

  concluir(): void {
    if (this.opExecucao === NENHUM_PEDIDO) return;
    this.opConcluida = this.opExecucao;
    this.opExecucao = NENHUM_PEDIDO;
  }

  /** STOP → RUN. Com o DB não retentivo, tudo volta ao valor inicial (0); a batelada em curso se perde. */
  stopRun(retentivo: boolean): void {
    if (!retentivo) {
      this.seqPedido = 0;
      this.numeroOp = NENHUM_PEDIDO;
      this.ecoSeq = 0;
      this.resultado = 0;
      this.opConcluida = NENHUM_PEDIDO;
    }
    this.opExecucao = NENHUM_PEDIDO;
  }
}

/** O MES, como o despacho: lê, reconcilia se preciso, trata o eco e a conclusão, escolhe e grava o próximo. */
class Mes {
  ops = new Map<number, EstadoOp>();
  /** Ordem de preferência da fila (o PCP pode trocar). */
  prioridade: number[] = [];
  aperto: EstadoAperto | null = null;
  ultimaConcluidaTratada = 0;
  clp: Clp;

  constructor(clp: Clp, ops: number[]) {
    this.clp = clp;
    for (const n of ops) this.ops.set(n, 'na_fila');
    this.prioridade = [...ops];
  }

  /** O que faz o despacho quando a gravação falha, o MES reinicia ou a comunicação volta. */
  esquecer(): void {
    this.aperto = null;
  }

  private aplicar(e: EventoAperto): void {
    const atual = this.ops.get(e.numeroOp);
    if (atual !== 'enviada') return;
    this.ops.set(e.numeroOp, e.tipo === 'recebida' ? 'em_producao' : e.tipo === 'recusada' ? 'recusada' : 'na_fila');
  }

  ciclo(opcoes: { leituraFalha?: boolean; antesDeGravar?: () => void } = {}): void {
    if (opcoes.leituraFalha) return; // o aperto fica como estava
    const c = this.clp;
    const leitura = { ...c }; // a leitura é uma foto do DB
    const ops = { opExecucao: leitura.opExecucao, opConcluida: leitura.opConcluida };

    if (!this.aperto) {
      const enviadas = [...this.ops].filter(([, e]) => e === 'enviada').map(([n]) => n);
      const rec = reconciliarAperto(
        { seqPedido: leitura.seqPedido, numeroOp: leitura.numeroOp, ecoSeq: leitura.ecoSeq, resultado: leitura.resultado, ...ops },
        enviadas,
      );
      this.aperto = rec.estado;
      rec.eventos.forEach((e) => this.aplicar(e));
    }
    const eco = aoLerEco(this.aperto, leitura.ecoSeq, leitura.resultado, ops);
    this.aperto = eco.estado;
    eco.eventos.forEach((e) => this.aplicar(e));

    // verificarConclusao
    const n = leitura.opConcluida;
    if (n !== 0 && n !== this.ultimaConcluidaTratada) {
      if (this.ops.get(n) === 'enviada') this.ops.set(n, 'em_producao');
      if (this.ops.get(n) === 'em_producao') this.ops.set(n, 'produzida');
      this.ultimaConcluidaTratada = n;
    }

    // escolherProximo
    const disponivel = pedidoDisponivel(this.aperto);
    const desejado =
      this.prioridade.find((o) => this.ops.get(o) === 'na_fila' || (o === disponivel && this.ops.get(o) === 'enviada')) ??
      NENHUM_PEDIDO;
    let novoSeq: number | null = null;
    if (desejado !== disponivel || pedidoVelhoNoClp(this.aperto, leitura.seqPedido, leitura.numeroOp, leitura.ecoSeq)) {
      if (desejado !== NENHUM_PEDIDO) this.ops.set(desejado, 'enviada');
      const d = disponibilizar(this.aperto, desejado);
      this.aperto = d.estado;
      novoSeq = d.seqPedido;
    }

    opcoes.antesDeGravar?.(); // o CLP rodando entre a leitura e a gravação do MES
    c.seqPedido = this.aperto.ultimoSeq;
    c.numeroOp = pedidoDisponivel(this.aperto);
    if (novoSeq !== null) this.aperto = escritaConfirmada(this.aperto, novoSeq);
  }
}

const A = 101;
const B = 102;
const C = 103;

function semRepetir(clp: Clp): void {
  assert.equal(new Set(clp.produzidas).size, clp.produzidas.length, `produzidas duas vezes: ${clp.produzidas.join(', ')}`);
}

/** Produz tudo até o fim e confere que cada OP saiu uma vez só e nenhuma ficou para trás. */
function terminar(mes: Mes, clp: Clp, ops: number[]): void {
  for (let i = 0; i < 20; i++) {
    clp.concluir();
    mes.ciclo();
    clp.pegar();
    mes.ciclo();
  }
  semRepetir(clp);
  assert.deepEqual([...clp.produzidas].sort(), [...ops].sort());
  for (const n of ops) assert.equal(mes.ops.get(n), 'produzida', `OP ${n} ficou ${mes.ops.get(n)}`);
}

/** O começo do cenário da revisão (I1): A disponível; o MES troca por B no mesmo instante em que o CLP pega A. */
function corrida(): { clp: Clp; mes: Mes } {
  const clp = new Clp();
  const mes = new Mes(clp, [A, B]);
  mes.ciclo(); // grava Seq 11 / A
  assert.equal(clp.numeroOp, A);
  assert.equal(mes.ops.get(A), 'enviada');
  mes.prioridade = [B, A]; // o PCP passou B na frente
  mes.ciclo({ antesDeGravar: () => clp.pegar() }); // leu Eco 10, decidiu trocar; o CLP pegou A; grava Seq 12 / B
  assert.deepEqual([clp.seqPedido, clp.numeroOp, clp.ecoSeq, clp.opExecucao], [12, B, 11, A]);
  return { clp, mes };
}

test('I1: troca na corrida, leitura falha e o MES reconcilia: A é a que o CLP pegou, não volta à fila', () => {
  const { clp, mes } = corrida();
  mes.ciclo({ leituraFalha: true });
  mes.esquecer(); // o pior caso: sem memória do que gravou (gravação falhou, MES reiniciou)
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'em_producao');
  assert.equal(mes.ops.get(B), 'enviada');
  assert.equal(clp.numeroOp, B);
  terminar(mes, clp, [A, B]);
});

test('I1: troca na corrida e leitura falha, com o aperto guardado: o eco antigo diz que A foi pega', () => {
  const { clp, mes } = corrida();
  mes.ciclo({ leituraFalha: true });
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'em_producao');
  assert.equal(mes.ops.get(B), 'enviada');
  terminar(mes, clp, [A, B]);
});

test('I1: o CLP termina A antes de o MES ler de novo: OpConcluida = A conclui A, não a devolve à fila', () => {
  const { clp, mes } = corrida();
  clp.concluir(); // OpExecucao 0, OpConcluida A
  mes.esquecer();
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'produzida');
  assert.equal(mes.ops.get(B), 'enviada');
  terminar(mes, clp, [A, B]);
});

test('I1: o CLP termina A e já pega B enquanto o MES não lê: as duas saem uma vez só', () => {
  const { clp, mes } = corrida();
  clp.concluir();
  clp.pegar(); // EcoSeq 12, OpExecucao B, OpConcluida A
  mes.esquecer();
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'produzida');
  assert.equal(mes.ops.get(B), 'em_producao');
  terminar(mes, clp, [A, B]);
});

test('I1: o eco de A foi sobrescrito pelo de B, mas OpConcluida = A: A não volta à fila (aperto guardado)', () => {
  const { clp, mes } = corrida();
  clp.concluir();
  clp.pegar();
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'produzida');
  assert.equal(mes.ops.get(B), 'em_producao');
  terminar(mes, clp, [A, B]);
});

test('reconciliar: a OP do pedido no DB que o CLP já tem não fica disponível de novo (estado deixado pelo erro antigo)', () => {
  // o DB oferece A com um SeqPedido novo, mas o CLP já está produzindo A (pegou num SeqPedido anterior)
  const clp = new Clp();
  Object.assign(clp, { seqPedido: 14, numeroOp: A, ecoSeq: 13, opExecucao: A, produzidas: [A] });
  const mes = new Mes(clp, [A, B]);
  mes.ops.set(A, 'enviada');
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'em_producao');
  assert.equal(clp.numeroOp, B); // SeqPedido novo, com B
  assert.equal(clp.seqPedido, 15);
  terminar(mes, clp, [A, B]);
});

test('reconciliar: OP enviada que o CLP não tem e não está no DB volta à fila; a do DB continua disponível', () => {
  const r = reconciliarAperto(
    { seqPedido: 12, numeroOp: B, ecoSeq: 11, resultado: 0, opExecucao: C, opConcluida: 0 },
    [A, B],
  );
  assert.deepEqual(r.eventos, [{ tipo: 'retirada', numeroOp: A }]);
  assert.equal(pedidoDisponivel(r.estado), B);
});

test('reconciliar: pedido do DB ecoado vira recebida ou recusada pelo Resultado', () => {
  const l = { seqPedido: 12, numeroOp: B, ecoSeq: 12, opExecucao: 0, opConcluida: 0 };
  assert.deepEqual(reconciliarAperto({ ...l, resultado: 0 }, [B]).eventos, [{ tipo: 'recebida', numeroOp: B }]);
  assert.deepEqual(reconciliarAperto({ ...l, resultado: 3 }, [B]).eventos, [{ tipo: 'recusada', numeroOp: B, resultado: 3 }]);
});

test('STOP → RUN rápido com o DB não retentivo: o MES regrava o pedido e o CLP o pega uma vez só', () => {
  const clp = new Clp();
  const mes = new Mes(clp, [A, B]);
  mes.ciclo();
  clp.pegar(); // A em produção
  mes.ciclo(); // A recebida; B disponível
  assert.equal(mes.ops.get(A), 'em_producao');
  clp.concluir();
  mes.ciclo();
  clp.stopRun(false); // VidaClp, EcoSeq, SeqPedido, NumeroOp, OpConcluida voltam a 0
  mes.ciclo(); // o aperto guardado regrava SeqPedido/NumeroOp
  assert.equal(clp.numeroOp, B);
  assert.notEqual(clp.seqPedido, clp.ecoSeq);
  terminar(mes, clp, [A, B]);
});

test('STOP → RUN com o DB não retentivo e o MES sem memória: a enviada volta à fila e sai uma vez só', () => {
  const clp = new Clp();
  const mes = new Mes(clp, [A, B]);
  mes.ciclo();
  clp.pegar();
  mes.ciclo();
  clp.concluir();
  mes.ciclo();
  clp.stopRun(false);
  mes.esquecer(); // a comunicação caiu durante o STOP e voltou: reconcilia com o DB zerado
  mes.ciclo();
  assert.equal(clp.numeroOp, B);
  terminar(mes, clp, [A, B]);
});

test('STOP → RUN no meio da batelada: a OP perdida fica em produção (só registro manual), nunca concluída sozinha', () => {
  const clp = new Clp();
  const mes = new Mes(clp, [A]);
  mes.ciclo();
  clp.pegar();
  mes.ciclo();
  clp.stopRun(true);
  for (let i = 0; i < 5; i++) mes.ciclo();
  assert.equal(mes.ops.get(A), 'em_producao');
  semRepetir(clp);
});

test('EcoSeq zerado não parece o eco de um pedido: SeqPedido nunca é 0, nem depois de 65535', () => {
  const clp = new Clp();
  Object.assign(clp, { seqPedido: 65535, ecoSeq: 65535 });
  const mes = new Mes(clp, [A]);
  mes.ciclo();
  assert.equal(clp.seqPedido, 1);
  clp.stopRun(false); // EcoSeq 0
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'enviada'); // o CLP não pegou: continua esperando
  terminar(mes, clp, [A]);
});

test('OpConcluida repetida em várias leituras e reconciliações não muda nada nem reoferece a OP', () => {
  const clp = new Clp();
  const mes = new Mes(clp, [A]);
  mes.ciclo();
  clp.pegar();
  mes.ciclo();
  clp.concluir();
  for (let i = 0; i < 3; i++) {
    mes.ciclo();
    mes.esquecer();
    mes.ultimaConcluidaTratada = 0; // como ao restabelecer a comunicação
  }
  mes.ciclo();
  assert.equal(mes.ops.get(A), 'produzida');
  assert.equal(clp.numeroOp, NENHUM_PEDIDO);
  clp.pegar();
  semRepetir(clp);
});

test('aoLerEco: envio coberto por outro cuja OP o CLP diz ter vira recebida, não retirada', () => {
  let e: EstadoAperto = { ultimoSeq: 10, semEco: [] };
  for (const n of [A, B]) {
    const d = disponibilizar(e, n);
    e = escritaConfirmada(d.estado, d.seqPedido);
  }
  const r = aoLerEco(e, 10, 0, { opExecucao: 0, opConcluida: A });
  assert.deepEqual(r.eventos, [{ tipo: 'recebida', numeroOp: A }]);
  assert.equal(pedidoDisponivel(r.estado), B);
});
