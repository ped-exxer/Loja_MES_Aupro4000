// Progresso de uma grandeza da OP em direção à meta da receita, contado de onde ela partiu. Serve nos dois
// sentidos: a temperatura do TQ-01 (TIT-104) pode precisar aquecer ou resfriar até a meta.

export type SentidoProgresso = 'aquecendo' | 'resfriando';

export type ProgressoMeta = {
  /** 'aquecendo' (partiu abaixo da meta), 'resfriando' (partiu acima) ou null (partiu já na meta). */
  sentido: SentidoProgresso | null;
  /** De 0 (no ponto de partida) a 1 (na meta ou além dela). */
  fracao: number;
};

/** Abaixo desta diferença (°C) entre a partida e a meta, a grandeza já partiu na meta. */
export const BANDA_PARTIDA_NA_META = 0.05;

/**
 * Progresso = (inicio − atual) / (inicio − meta), limitado a 0–1. Sem ponto de partida ou sem meta conhecidos,
 * devolve null: a tela mostra só o valor e a meta, sem barra.
 */
export function progressoAteMeta(inicio: number | null | undefined, atual: number, meta: number | null | undefined): ProgressoMeta | null {
  if (inicio === null || inicio === undefined || meta === null || meta === undefined) return null;
  if (!Number.isFinite(inicio) || !Number.isFinite(meta) || !Number.isFinite(atual)) return null;
  const falta = inicio - meta;
  if (Math.abs(falta) < BANDA_PARTIDA_NA_META) return { sentido: null, fracao: 1 };
  const fracao = Math.min(1, Math.max(0, (inicio - atual) / falta));
  return { sentido: falta < 0 ? 'aquecendo' : 'resfriando', fracao };
}
