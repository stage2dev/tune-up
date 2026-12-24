import { describe, expect, it } from 'vitest';
import type { Execucao } from '../api/tipos';
import type { Fase } from './dev/tipos';
import { partesEsperando, prontasHoje } from './logicaInicio';

const fase = {
  numero: '013',
  partes: [
    { id: 'A', status: 'rodando' },
    { id: 'B', status: 'pendente', prerequisito: 'Parte A' },
    { id: 'C', status: 'pendente', prerequisito: 'nenhum' },
  ],
} as unknown as Fase;

describe('Inicio', () => {
  it('mostra o motivo de quem espera, so em fase com algo rodando', () => {
    expect(partesEsperando([fase], [{ fase: '13' }])).toEqual([{ fase: '013', parte: 'B', motivo: 'Espera a Parte A' }]);
    expect(partesEsperando([fase], [])).toEqual([]);
  });

  it('pronto hoje: so o que terminou e comecou hoje', () => {
    const agora = new Date(2026, 11, 24, 15).getTime();
    const e = (id: string, estado: string, dia: number) => ({ id, estado, iniciada_em: new Date(2026, 11, dia, 9).toISOString() }) as Execucao;
    expect(prontasHoje([e('a', 'terminou', 24), e('b', 'terminou', 23), e('c', 'rodando', 24)], agora).map((x) => x.id)).toEqual(['a']);
  });
});
