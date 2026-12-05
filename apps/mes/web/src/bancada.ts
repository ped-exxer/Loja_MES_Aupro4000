// A bancada ao vivo: o estado que o MES publica a cada ciclo. Fica guardado fora das páginas, para o topo mostrar a
// comunicação com o CLP em todas elas sem cada tela abrir a sua própria escuta.

import { useSyncExternalStore } from 'react';
import { api, ouvirEvento } from '@aupro/interface';
import type { Bancada } from '@aupro/interface';

type Vivo = { bancada: Bancada | null };

let vivo: Vivo = { bancada: null };
const ouvintes = new Set<() => void>();
let iniciado = false;

function receber(bancada: Bancada): void {
  vivo = { bancada };
  for (const o of ouvintes) o();
}

function iniciar(): void {
  if (iniciado) return;
  iniciado = true;
  ouvirEvento<Bancada>('bancada', receber);
  // o primeiro estado sem esperar o próximo ciclo
  api<Bancada>('/api/mes/bancada').then((b) => vivo.bancada ?? receber(b), () => undefined);
}

export function useBancada(): Vivo {
  return useSyncExternalStore(
    (aviso) => {
      iniciar();
      ouvintes.add(aviso);
      return () => ouvintes.delete(aviso);
    },
    () => vivo,
  );
}
