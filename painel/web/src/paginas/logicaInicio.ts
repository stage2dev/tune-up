// Funcoes puras dos blocos do Inicio.
import type { Execucao } from '../api/tipos';
import { lerPrerequisito, paraMs } from './dev/logica';
import type { Fase } from './dev/tipos';

/** Partes que esperam outra, nas fases que tem algo rodando agora. */
export function partesEsperando(fases: Fase[], rodando: Pick<Execucao, 'fase'>[]) {
  const emAndamento = new Set(rodando.filter((e) => e.fase).map((e) => Number(e.fase)));
  return fases
    .filter((f) => emAndamento.has(Number(f.numero)))
    .flatMap((f) =>
      f.partes
        .filter((p) => p.status === 'pendente')
        .flatMap((p) => {
          const { bloqueio } = lerPrerequisito(p.prerequisito, f.partes, p.id, f.numero);
          return bloqueio ? [{ fase: f.numero, parte: p.id, motivo: bloqueio.charAt(0).toUpperCase() + bloqueio.slice(1) }] : [];
        }),
    );
}

/** shortcut: o servidor nao manda a hora do fim; "hoje" vale pelo dia em que comecou. */
export function prontasHoje(execucoes: Execucao[], agora: number): Execucao[] {
  const hoje = new Date(agora).toDateString();
  return execucoes.filter((e) => {
    const t = paraMs(e.iniciada_em);
    return e.estado === 'terminou' && t !== null && new Date(t).toDateString() === hoje;
  });
}
