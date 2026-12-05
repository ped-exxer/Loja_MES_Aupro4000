// Entradas inválidas nas rotas do MES: sempre 4xx, nunca 500. Sem banco: o "MES" aqui é de mentira e só registra o
// que as rotas lhe pedem (a validação tem de barrar o pedido ruim antes de chegar a ele).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import Fastify, { type FastifyInstance } from 'fastify';
import { ALARME, CONEXAO_CLP_PADRAO, ESTADO_CLP, RECUSA, TEMPO_VIDA_MS, tabelaAlarmes } from '@aupro/contrato-clp';
import type { PedidoOrdem } from '@aupro/dominio';
import { registrarRotasAdministracao } from './administracao.ts';
import { ErroGateway, criarClienteGateway, detalheDoMotivo, falhaDeRede, motivoDaFalha } from './cliente-gateway.ts';
import { validarConfiguracao, type Configuracao } from './configuracao.ts';
import { alarmeAtivoDe, eventosDeAlarme, filaRetida, gatewaySemResposta } from './despacho.ts';
import { MOTIVOS_PARADA, MOTIVO_DO_ALARME } from './esquema.ts';
import { registrarRotasIntegracao } from './integracao.ts';
import type { Mes, ResultadoEmissao } from './nucleo.ts';
import { registrarRotasMes } from './rotas.ts';

const CONFIGURACAO: Configuracao = {
  driver: 'simulado', ip: '192.168.0.1', rack: 0, slot: 1, numeroDb: 1, numeroDbProcesso: null, escalaSimulador: 20,
  margemPrazoMin: 5, inicioAula: 0,
};

/** Sobe as rotas do MES em volta de um MES de mentira; `chamadas` guarda o que chegou a ele. */
async function app(
  t: { after(fn: () => unknown): void },
  emissao?: (p: PedidoOrdem[]) => ResultadoEmissao,
  procurar: (c: unknown) => Promise<{ mes: number | null; processo: number | null }> = () => Promise.resolve({ mes: null, processo: null }),
) {
  const chamadas: { metodo: string; argumentos: unknown[] }[] = [];
  const registrar = <T>(metodo: string, resposta: T) => (...argumentos: unknown[]) => {
    chamadas.push({ metodo, argumentos });
    return Promise.resolve(resposta);
  };
  const mes = {
    ctx: { banco: null },
    despachante: { estado: () => ({ alarme: ALARME.pressaoAltaTq01 }) },
    emitirOrdens: (p: PedidoOrdem[]) => {
      chamadas.push({ metodo: 'emitirOrdens', argumentos: [p] });
      return Promise.resolve(emissao ? emissao(p) : { ok: true, numeros: p.map((_, i) => 100 + i), criadas: p.length });
    },
    cancelarOrdem: registrar('cancelarOrdem', 'inexistente'),
    fixar: registrar('fixar', true),
    registrarAbortada: registrar('registrarAbortada', false),
    abrirParada: registrar('abrirParada', { ok: false, codigo: 'motivo_invalido' }),
    encerrarParada: registrar('encerrarParada', false),
    estimarPrazos: registrar('estimarPrazos', []),
    andamento: registrar('andamento', []),
    mudancas: registrar('mudancas', { mudancas: [], ultimo: null }),
    dossie: registrar('dossie', null),
    paradas: registrar('paradas', []),
  } as unknown as Mes;
  const servidor: FastifyInstance = Fastify();
  registrarRotasMes(servidor, mes);
  registrarRotasIntegracao(servidor, mes);
  registrarRotasAdministracao(servidor, {
    // banco de mentira: guarda os valores de cada UPDATE (o salvar da configuração)
    banco: {
      query: (sql: string, valores: unknown[]) => {
        chamadas.push({ metodo: 'banco', argumentos: [sql, valores] });
        return Promise.resolve([{ affectedRows: 1 }]);
      },
    } as never,
    gateway: {
      falhaSimulada: registrar('falhaSimulada', undefined),
      procurar: (c: unknown) => {
        chamadas.push({ metodo: 'procurar', argumentos: [c] });
        return procurar(c);
      },
    } as never,
    tempoReal: { publicar: () => undefined },
    configuracao: { ler: async () => CONFIGURACAO, invalidar: () => undefined },
    conexaoPadrao: { ...CONEXAO_CLP_PADRAO, ip: '10.1.2.3' },
    reiniciar: registrar('reiniciar', undefined),
    aplicarNoGateway: registrar('aplicarNoGateway', undefined),
  });
  t.after(() => servidor.close());
  const pedir = async (metodo: 'GET' | 'POST' | 'PUT', url: string, corpo?: unknown, cru?: string) => {
    const r = await servidor.inject({
      method: metodo, url,
      ...(cru !== undefined ? { payload: cru, headers: { 'content-type': 'application/json' } } : corpo !== undefined ? { payload: corpo as object } : {}),
    });
    return { status: r.statusCode, corpo: r.body ? (JSON.parse(r.body) as Record<string, unknown>) : {} };
  };
  return { pedir, chamadas };
}

const ordem = { origem: 'loja:item:1', receita: { volume: 10, temperatura: 45, vazao: 4, pressao: 2 }, tolerancias: { temperatura: 2, volume: 0.5 } };

test('POST /api/ordens: corpo vazio, tipos errados e listas absurdas dão 400, sem chegar ao MES', async (t) => {
  const { pedir, chamadas } = await app(t);
  const ruins: unknown[] = [undefined, {}, { ordens: null }, { ordens: 'x' }, { ordens: [] }, { ordens: {} }, [ordem], 5,
    { ordens: Array.from({ length: 51 }, () => ordem) }];
  for (const corpo of ruins) {
    const r = await pedir('POST', '/api/ordens', corpo);
    assert.equal(r.status, 400, JSON.stringify(corpo)?.slice(0, 60));
    assert.equal(r.corpo.erro, 'pedido_invalido');
  }
  assert.equal((await pedir('POST', '/api/ordens', undefined, '{"ordens": [')).status, 400); // JSON cortado
  assert.equal((await pedir('POST', '/api/ordens', undefined, 'null')).status, 400);
  assert.equal(chamadas.length, 0);
});

test('POST /api/ordens: ordem malformada chega ao MES como receita inválida (que responde 422), nunca quebra a rota', async (t) => {
  let recebido: PedidoOrdem[] = [];
  const { pedir } = await app(t, (p) => {
    recebido = p;
    return { ok: false, codigo: 'receita_invalida', erros: [{ indice: 0, campo: 'volume', codigo: 'invalido' }] };
  });
  for (const o of [null, 5, 'x', [], {}, { receita: null, tolerancias: 'a' }, { receita: { volume: '10' } }]) {
    const r = await pedir('POST', '/api/ordens', { ordens: [o] });
    assert.equal(r.status, 422, JSON.stringify(o));
    assert.deepEqual(r.corpo.erros, [{ campo: 'ordens.0.volume', codigo: 'invalido' }]);
    assert.ok(Number.isNaN(recebido[0].receita.volume) && Number.isNaN(recebido[0].tolerancias.temperatura));
    assert.equal(recebido[0].origem, null);
  }
});

test('POST /api/ordens: prazo absurdo é 422; substitui só vale inteiro positivo', async (t) => {
  const { pedir, chamadas } = await app(t);
  for (const prazo of [-1, 0, 1e20]) {
    const r = await pedir('POST', '/api/ordens', { ordens: [ordem, { ...ordem, prazo }] });
    assert.equal(r.status, 422, String(prazo));
    assert.deepEqual(r.corpo.erros, [{ campo: 'ordens.1.prazo', codigo: 'invalido' }]);
  }
  assert.equal(chamadas.length, 0);

  const r = await pedir('POST', '/api/ordens', { ordens: [{ ...ordem, prazo: Date.now() + 60_000, substitui: 'abc' }, { ...ordem, substitui: 7 }] });
  assert.equal(r.status, 201);
  const [pedidos] = chamadas[0].argumentos as [PedidoOrdem[]];
  assert.equal(pedidos[0].substitui, undefined);
  assert.equal(pedidos[1].substitui, 7);
});

test('POST /api/ordens: 201 quando cria, 200 quando todas já existiam, 409 quando a OP a substituir está ativa', async (t) => {
  assert.equal((await (await app(t)).pedir('POST', '/api/ordens', { ordens: [ordem] })).status, 201);

  const repetida = await (await app(t, () => ({ ok: true, numeros: [41], criadas: 0 }))).pedir('POST', '/api/ordens', { ordens: [ordem] });
  assert.equal(repetida.status, 200);
  assert.deepEqual(repetida.corpo, { numeros: [41] });

  const ativa = await (await app(t, () => ({ ok: false, codigo: 'ordem_ativa', indice: 0, numero: 41 })))
    .pedir('POST', '/api/ordens', { ordens: [{ ...ordem, substitui: 41 }] });
  assert.equal(ativa.status, 409);
  assert.equal(ativa.corpo.erro, 'ordem_ativa');
  assert.equal(ativa.corpo.numero, 41);
});

test('rotas do contrato com parâmetros ruins: 400 ou 404, e a lista de andamento ignora o que não é número', async (t) => {
  const { pedir, chamadas } = await app(t);
  for (const desde of ['abc', '-1', '1.5']) assert.equal((await pedir('GET', `/api/ordens/mudancas?desde=${desde}`)).status, 400);
  assert.equal((await pedir('GET', '/api/ordens/mudancas?desde=1&desde=2')).status, 400); // parâmetro repetido
  assert.equal((await pedir('GET', '/api/ordens/mudancas')).status, 200);
  assert.equal((await pedir('GET', '/api/ordens/mudancas?desde=')).status, 200);
  assert.equal((await pedir('GET', '/api/ordens/abc')).status, 404);
  assert.equal((await pedir('GET', '/api/ordens/0')).status, 404);
  assert.equal((await pedir('POST', '/api/ordens/abc/cancelar')).status, 404);
  assert.equal((await pedir('POST', '/api/ordens/999/cancelar')).status, 409); // o MES diz "inexistente"
  for (const corpo of [undefined, {}, { receitas: 'x' }, { receitas: Array.from({ length: 51 }, () => ({})) }]) {
    assert.equal((await pedir('POST', '/api/ordens/prazos', corpo)).status, 400);
  }
  assert.equal((await pedir('POST', '/api/ordens/prazos', { receitas: [null, 5, {}] })).status, 200);

  chamadas.length = 0;
  assert.equal((await pedir('GET', '/api/ordens/andamento?numeros=1&numeros=9')).status, 200); // parâmetro repetido: ignora
  assert.equal((await pedir('GET', '/api/ordens/andamento?numeros=1,x,,3,-2,2.5')).status, 200);
  assert.equal((await pedir('GET', '/api/ordens/andamento')).status, 200);
  assert.deepEqual(chamadas.map((c) => c.argumentos[0]), [[], [1, 3], []]);
});

test('OP manual: tolerância ausente vira a padrão; em branco ou inválida chega inválida, não vira a padrão', async (t) => {
  const { pedir, chamadas } = await app(t);
  const receita = { volume: 10, temperatura: 45, vazao: 4, pressao: 2 };
  const tolerancias = () => (chamadas.at(-1)!.argumentos[0] as PedidoOrdem[])[0].tolerancias;
  await pedir('POST', '/api/mes/ordens', receita);
  assert.deepEqual(tolerancias(), { temperatura: 2, volume: 0.5 });
  await pedir('POST', '/api/mes/ordens', { ...receita, tolTemperatura: 1, tolVolume: 0.2 });
  assert.deepEqual(tolerancias(), { temperatura: 1, volume: 0.2 });
  // a tela manda o campo em branco como null (NaN não existe em JSON)
  await pedir('POST', '/api/mes/ordens', { ...receita, tolTemperatura: null, tolVolume: 'x' });
  assert.ok(Number.isNaN(tolerancias().temperatura) && Number.isNaN(tolerancias().volume));
});

test('rotas da tela do MES com corpo vazio ou errado: 4xx', async (t) => {
  const { pedir, chamadas } = await app(t, () => ({ ok: false, codigo: 'receita_invalida', erros: [{ indice: 0, campo: 'volume', codigo: 'invalido' }] }));
  assert.equal((await pedir('POST', '/api/mes/ordens', 'texto solto')).status, 415); // nem é JSON
  for (const corpo of [undefined, {}, [], { volume: '10' }]) {
    const r = await pedir('POST', '/api/mes/ordens', corpo);
    assert.equal(r.status, 422, JSON.stringify(corpo));
    assert.deepEqual(r.corpo.erros, [{ campo: 'volume', codigo: 'invalido' }]);
  }
  assert.equal((await pedir('POST', '/api/mes/ordens', undefined, 'null')).status, 422);
  for (const corpo of [undefined, {}, { posicao: 'a' }, { posicao: 0 }, { posicao: 1.5 }]) {
    assert.equal((await pedir('POST', '/api/mes/ordens/5/fixar', corpo)).status, 400, JSON.stringify(corpo));
  }
  assert.equal((await pedir('POST', '/api/mes/ordens/abc/fixar', { posicao: 1 })).status, 400);
  assert.equal((await pedir('POST', '/api/mes/ordens/5/fixar', { posicao: null })).status, 200); // soltar
  assert.equal((await pedir('POST', '/api/mes/ordens/abc/cancelar')).status, 404);
  assert.equal((await pedir('POST', '/api/mes/ordens/abc/registrar-abortada')).status, 409);
  assert.equal((await pedir('POST', '/api/mes/paradas')).status, 409); // sem motivo
  assert.equal((await pedir('POST', '/api/mes/paradas', { motivo: { a: 1 } })).status, 409);
  assert.equal((await pedir('POST', '/api/mes/paradas/abc/encerrar')).status, 409);
  assert.equal((await pedir('GET', '/api/mes/ordens/abc')).status, 404);
  assert.ok(!chamadas.some((c) => c.metodo === 'fixar' && c.argumentos[1] !== null), 'posição inválida não chega ao MES');
});

test('GET /api/mes/paradas sugere o motivo do intertravamento ativo', async (t) => {
  const { pedir } = await app(t);
  const r = await pedir('GET', '/api/mes/paradas');
  assert.equal(r.status, 200);
  assert.equal(r.corpo.sugerido, 'psh103');
  assert.deepEqual(r.corpo.motivos, [...MOTIVOS_PARADA]);
});

test('rotas de administração com corpo vazio ou errado: 422, sem aplicar nada', async (t) => {
  const { pedir, chamadas } = await app(t);
  for (const corpo of [undefined, {}, [], { driver: 'x' }, { ...CONFIGURACAO, ip: '999.1.1.1' }, { ...CONFIGURACAO, numeroDb: '1' }]) {
    const r = await pedir('PUT', '/api/admin/configuracao', corpo);
    assert.equal(r.status, 422, JSON.stringify(corpo));
    assert.equal(r.corpo.erro, 'configuracao_invalida');
  }
  assert.equal((await pedir('POST', '/api/admin/procurar-db', { ip: 'bancada' })).status, 422);
  assert.equal((await pedir('POST', '/api/admin/procurar-db', { rack: 99 })).status, 422);
  assert.equal(chamadas.length, 0);
  // falha do simulador: o corpo vai ao gateway, que é quem valida (aqui o gateway de mentira aceita tudo)
  assert.equal((await pedir('POST', '/api/admin/simulador/falha')).status, 200);
  assert.deepEqual(chamadas[0], { metodo: 'falhaSimulada', argumentos: ['undefined', undefined] });
  await pedir('POST', '/api/admin/simulador/falha', { falha: 'alarme', alarme: ALARME.emergencia });
  assert.deepEqual(chamadas[1].argumentos, ['alarme', ALARME.emergencia]);
  await pedir('POST', '/api/admin/simulador/falha', { falha: 'alarme', alarme: '1' });
  assert.deepEqual(chamadas[2].argumentos, ['alarme', undefined]);
});

test('GET /api/admin/configuracao/padrao devolve o padrão da instalação, sem gravar', async (t) => {
  const { pedir, chamadas } = await app(t);
  const r = await pedir('GET', '/api/admin/configuracao/padrao');
  assert.equal(r.status, 200);
  assert.deepEqual(r.corpo, {
    driver: 's7', ip: '10.1.2.3', rack: 0, slot: 1, numeroDb: 40, numeroDbProcesso: 41, escalaSimulador: 20, margemPrazoMin: 5,
  });
  assert.equal(chamadas.length, 0);
  // o padrão passa na validação da tela
  assert.ok(validarConfiguracao(r.corpo).ok);
});

const BANCADA = { ...CONFIGURACAO, driver: 's7', ip: '10.0.100.20', numeroDb: 7, numeroDbProcesso: 8 } as const;
/** Valores gravados no banco pelo último salvar: [driver, ip, rack, slot, numeroDb, numeroDbProcesso, escala, margem]. */
const gravado = (chamadas: { metodo: string; argumentos: unknown[] }[]) => chamadas.filter((c) => c.metodo === 'banco').at(-1)?.argumentos[1];

test('PUT /api/admin/configuracao na bancada: procura os DBs pela assinatura e grava os achados', async (t) => {
  const { pedir, chamadas } = await app(t, undefined, () => Promise.resolve({ mes: 40, processo: 41 }));
  const r = await pedir('PUT', '/api/admin/configuracao', BANCADA);
  assert.equal(r.status, 200);
  assert.deepEqual(r.corpo.procura, { mes: 40, processo: 41, erro: null });
  assert.equal((r.corpo.configuracao as Configuracao).numeroDb, 40);
  // procura com a configuração da tela, antes de gravar
  const procura = chamadas.find((c) => c.metodo === 'procurar');
  assert.equal((procura?.argumentos[0] as Configuracao).ip, '10.0.100.20');
  assert.deepEqual(gravado(chamadas), ['s7', '10.0.100.20', 0, 1, 40, 41, 20, 5]);
  const aplicado = chamadas.find((c) => c.metodo === 'aplicarNoGateway')?.argumentos[0] as Configuracao;
  assert.equal(aplicado.numeroDb, 40);
  assert.equal(aplicado.numeroDbProcesso, 41);
});

test('PUT /api/admin/configuracao na bancada: DB MES não achado ou CPU sem resposta salva o resto, com os DBs que já estavam', async (t) => {
  const naoAchou = await app(t, undefined, () => Promise.resolve({ mes: null, processo: null }));
  const r = await naoAchou.pedir('PUT', '/api/admin/configuracao', { ...BANCADA, margemPrazoMin: 9 });
  assert.equal(r.status, 200);
  assert.deepEqual(r.corpo.procura, { mes: null, processo: null, erro: 'db_nao_encontrado' });
  assert.deepEqual(gravado(naoAchou.chamadas), ['s7', '10.0.100.20', 0, 1, 7, 8, 20, 9]);

  // só o MB_Simulador achado: ele é gravado, o DB MES fica como estava
  const soProcesso = await app(t, undefined, () => Promise.resolve({ mes: null, processo: 41 }));
  const r2 = await soProcesso.pedir('PUT', '/api/admin/configuracao', BANCADA);
  assert.equal((r2.corpo.procura as { erro: string }).erro, 'db_nao_encontrado');
  assert.deepEqual(gravado(soProcesso.chamadas), ['s7', '10.0.100.20', 0, 1, 7, 41, 20, 5]);

  const semConexao = await app(t, undefined, () => Promise.reject(new ErroGateway('sem_conexao', 'S7: tempo esgotado')));
  const r3 = await semConexao.pedir('PUT', '/api/admin/configuracao', BANCADA);
  assert.equal(r3.status, 200);
  assert.equal((r3.corpo.procura as { erro: string }).erro, 'sem_conexao');
  assert.deepEqual(gravado(semConexao.chamadas), ['s7', '10.0.100.20', 0, 1, 7, 8, 20, 5]);
  assert.ok(semConexao.chamadas.some((c) => c.metodo === 'aplicarNoGateway'));
});

test('PUT /api/admin/configuracao no simulador: não procura DB nenhum', async (t) => {
  const { pedir, chamadas } = await app(t, undefined, () => Promise.reject(new Error('não devia procurar')));
  const r = await pedir('PUT', '/api/admin/configuracao', CONFIGURACAO);
  assert.equal(r.status, 200);
  assert.equal(r.corpo.procura, null);
  assert.ok(!chamadas.some((c) => c.metodo === 'procurar'));
  assert.deepEqual(gravado(chamadas), ['simulado', '192.168.0.1', 0, 1, 1, null, 20, 5]);
});

test('validarConfiguracao aceita a boa e devolve só os campos da configuração', () => {
  const v = validarConfiguracao({ ...CONFIGURACAO, extra: 1 } as never);
  assert.ok(v.ok);
  assert.deepEqual(v.valor, {
    driver: 'simulado', ip: '192.168.0.1', rack: 0, slot: 1, numeroDb: 1, numeroDbProcesso: null, escalaSimulador: 20, margemPrazoMin: 5,
  });
  const ruim = validarConfiguracao({ ...CONFIGURACAO, ip: '10.0.0.256', slot: 40, numeroDbProcesso: 0, escalaSimulador: 0 });
  assert.ok(!ruim.ok);
  assert.deepEqual(ruim.erros.map((e) => e.campo).sort(), ['escalaSimulador', 'ip', 'numeroDbProcesso', 'slot']);
});

test('cada alarme do CLP tem um motivo de parada, e todos estão na lista da tela', () => {
  for (const a of tabelaAlarmes()) {
    if (a.codigo === ALARME.nenhum) continue;
    const motivo = MOTIVO_DO_ALARME[a.codigo];
    assert.ok(motivo, `alarme ${a.nome} sem motivo de parada`);
    assert.ok((MOTIVOS_PARADA as readonly string[]).includes(motivo));
  }
  assert.equal(MOTIVO_DO_ALARME[ALARME.nenhum], undefined);
  assert.equal(new Set(MOTIVOS_PARADA).size, MOTIVOS_PARADA.length);
});

test('eventosDeAlarme: registra o fim do alarme que saiu e o começo do que entrou, com o código', () => {
  assert.deepEqual(eventosDeAlarme(0, 0), []);
  assert.deepEqual(eventosDeAlarme(2, 2), []);
  assert.deepEqual(eventosDeAlarme(0, 2), [{ tipo: 'alarme', detalhe: 'Alarme 2' }]);
  assert.deepEqual(eventosDeAlarme(2, 0), [{ tipo: 'alarme_fim', detalhe: 'Alarme 2' }]);
  assert.deepEqual(eventosDeAlarme(2, 1), [{ tipo: 'alarme_fim', detalhe: 'Alarme 2' }, { tipo: 'alarme', detalhe: 'Alarme 1' }]);
  assert.deepEqual(eventosDeAlarme(0, 999), [{ tipo: 'alarme', detalhe: 'Alarme 999' }]); // código fora da tabela também fica registrado
});

test('alarmeAtivoDe: o MES que sobe com um alarme já registrado não o registra de novo', () => {
  assert.equal(alarmeAtivoDe(null), 0);
  assert.equal(alarmeAtivoDe({ tipo: 'alarme_fim', detalhe: 'Alarme 2' }), 0);
  assert.equal(alarmeAtivoDe({ tipo: 'alarme', detalhe: 'Alarme 2' }), 2);
  assert.equal(alarmeAtivoDe({ tipo: 'alarme', detalhe: null }), 0);
  // o alarme continua ativo depois de o MES reiniciar: nada a registrar; se passou enquanto o MES estava fora, só o fim
  assert.deepEqual(eventosDeAlarme(alarmeAtivoDe({ tipo: 'alarme', detalhe: 'Alarme 2' }), 2), []);
  assert.deepEqual(eventosDeAlarme(alarmeAtivoDe({ tipo: 'alarme', detalhe: 'Alarme 2' }), 0), [{ tipo: 'alarme_fim', detalhe: 'Alarme 2' }]);
});

test('filaRetida: recusa por "bancada em falha" retém a fila enquanto a falha continua (sem laço de recusas)', () => {
  const { pressaoAltaTq01: alarme, nenhum } = ALARME;
  const { ocioso, emFalha } = ESTADO_CLP;
  // recusa 6 com a bancada em falha (pelo Alarme ou pelo Estado): retém
  assert.equal(filaRetida(false, RECUSA.bancadaEmFalha, alarme, emFalha), true);
  assert.equal(filaRetida(false, RECUSA.bancadaEmFalha, nenhum, emFalha), true);
  assert.equal(filaRetida(false, RECUSA.bancadaEmFalha, alarme, ocioso), true);
  // continua retida nos ciclos seguintes, enquanto a falha continua; solta na primeira leitura sem falha
  assert.equal(filaRetida(true, null, alarme, emFalha), true);
  assert.equal(filaRetida(true, null, nenhum, ocioso), false);
  // a falha já tinha passado quando a recusa chegou: não retém
  assert.equal(filaRetida(false, RECUSA.bancadaEmFalha, nenhum, ocioso), false);
  // recusa por faixa, ou só a falha (produção desligada: o CLP não pega), não retêm: a OP fica disponível ao CLP
  assert.equal(filaRetida(false, RECUSA.temperaturaForaDaFaixa, alarme, emFalha), false);
  assert.equal(filaRetida(false, null, alarme, emFalha), false);
});

test('gatewaySemResposta: a queda conta da última leitura boa, não do começo do ciclo que falhou', () => {
  // última leitura boa em 0; o ciclo que começou em 500 levou 4,5 s até o tempo-limite (5000): já são 5 s sem resposta
  assert.equal(gatewaySemResposta(0, 500, TEMPO_VIDA_MS), true);
  assert.equal(gatewaySemResposta(0, 500, TEMPO_VIDA_MS - 1), false);
  // o MES acabou de subir e nunca leu: conta da primeira falha
  assert.equal(gatewaySemResposta(null, 1000, 1000 + TEMPO_VIDA_MS - 1), false);
  assert.equal(gatewaySemResposta(null, 1000, 1000 + TEMPO_VIDA_MS), true);
});

test('falha do gateway vira código (a tela traduz), com o detalhe técnico só quando diz algo', async () => {
  const { createServer } = await import('node:http');
  const cliente = (porta: number) => criarClienteGateway(`http://127.0.0.1:${porta}`);
  const motivoDe = async (p: Promise<unknown>) => {
    try {
      await p;
    } catch (erro) {
      return motivoDaFalha(erro);
    }
    throw new Error('não falhou');
  };

  // nada escutando na porta: conexão recusada, com o endereço como detalhe
  const livre = createServer();
  await new Promise<void>((ok) => livre.listen(0, '127.0.0.1', ok));
  const portaLivre = (livre.address() as { port: number }).port;
  await new Promise((ok) => livre.close(ok));
  const recusada = await motivoDe(cliente(portaLivre).ler());
  assert.equal(recusada.codigo, 'gateway_conexao_recusada');
  assert.match(recusada.tecnico ?? '', /ECONNREFUSED/);

  // o gateway aceita e não responde: tempo esgotado, sem o "The operation was aborted due to timeout"
  const mudo = createServer(() => undefined);
  await new Promise<void>((ok) => mudo.listen(0, '127.0.0.1', ok));
  const esgotado = await motivoDe(cliente((mudo.address() as { port: number }).port).saude());
  mudo.closeAllConnections();
  await new Promise((ok) => mudo.close(ok));
  assert.deepEqual(esgotado, { codigo: 'gateway_tempo_esgotado', tecnico: null });

  // nome que não resolve (o contêiner do gateway parado): inacessível
  const semNome = Object.assign(new TypeError('fetch failed'), { cause: Object.assign(new Error('getaddrinfo ENOTFOUND gateway'), { code: 'ENOTFOUND' }) });
  assert.deepEqual(falhaDeRede(semNome), { codigo: 'gateway_inacessivel', tecnico: 'getaddrinfo ENOTFOUND gateway' });
  // "fetch failed" sem causa conhecida: sem resposta, e a mensagem genérica não vira detalhe
  assert.deepEqual(falhaDeRede(new TypeError('fetch failed')), { codigo: 'gateway_sem_resposta', tecnico: null });

  // o gateway respondeu com erro (não fala com o CLP): o código dele, com a mensagem como detalhe
  assert.deepEqual(motivoDaFalha(new ErroGateway('sem_conexao', 'não conectou em 10.0.100.20')), { codigo: 'sem_conexao', tecnico: 'não conectou em 10.0.100.20' });
  assert.deepEqual(motivoDaFalha(new ErroGateway('interno', 'interno')), { codigo: 'interno', tecnico: null });
  assert.equal(detalheDoMotivo({ codigo: 'gateway_tempo_esgotado', tecnico: null }), 'gateway_tempo_esgotado');
  assert.equal(detalheDoMotivo({ codigo: 'sem_conexao', tecnico: 'não conectou' }), 'sem_conexao: não conectou');
});
