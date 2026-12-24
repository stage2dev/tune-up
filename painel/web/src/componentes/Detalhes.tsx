// O que e tecnico fica fechado atras de "detalhes". <details> nativo: segue aberto quando os dados recarregam.
import type { ReactNode } from 'react';

export function Detalhes({ resumo = 'detalhes', aberto, className = '', children }: { resumo?: string; aberto?: boolean; className?: string; children: ReactNode }) {
  return (
    <details open={aberto || undefined} className={`min-w-0 text-xs text-[var(--color-text-secondary)] ${className}`}>
      <summary className="cursor-pointer py-3">{resumo}</summary>
      <div className="grid grid-cols-[minmax(0,1fr)] gap-2 justify-items-start pb-1">{children}</div>
    </details>
  );
}

/** Avisos tecnicos (arquivo, erro cru): uma frase sobre o que isso quer dizer e o texto inteiro atras de "detalhes". */
export function AvisosTecnicos({ frase, avisos }: { frase: string; avisos: string[] }) {
  if (avisos.length === 0) return null;
  return (
    <div className="min-w-0 text-xs text-[var(--color-text-secondary)]">
      <p>{frase}</p>
      <Detalhes resumo={avisos.length === 1 ? 'detalhes (1 aviso)' : `detalhes (${avisos.length} avisos)`}>
        <ul className="grid grid-cols-1 gap-1 list-disc pl-4">
          {avisos.map((a, i) => <li key={i} className="break-words">{a}</li>)}
        </ul>
      </Detalhes>
    </div>
  );
}

/** Mensagem com cara de erro de programa: nome de arquivo, caminho, [Errno], excecao. */
export const ehTecnico = (t: string): boolean => /\[Errno|Traceback|\b\w+(?:Error|Exception)\b|\b[\w-]+\.(?:py|json|jsonl|toml|md)\b|(?:[\w.-]+[\/\\]){2}/.test(t);
