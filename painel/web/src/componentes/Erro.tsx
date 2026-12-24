import { AlertTriangle } from 'lucide-react';
import { useSessao } from '../api/ganchos';
import { MSG_SEM_SERVIDOR } from '../api/cliente';
import { Botao } from './Botao';
import { Detalhes, ehTecnico } from './Detalhes';

/** Erro de carregamento, com botao "Tentar de novo" (passe refetch). */
export function Erro({ erro, aoTentar }: { erro: unknown; aoTentar?: () => void }) {
  const msg = erro instanceof Error && erro.message ? erro.message : 'Algo deu errado.';
  // a faixa do Layout ja disse que o painel nao responde e tem o unico "Tentar de novo" (recarrega tudo)
  const naFaixa = useSessao().isError && msg === MSG_SEM_SERVIDOR;
  const botao = aoTentar && (
    <Botao variante="secundario" className="mt-2 h-10" onClick={aoTentar}>
      Tentar de novo
    </Botao>
  );
  if (naFaixa) return null;
  return (
    <div
      role="alert"
      className="flex items-start gap-3 p-4 rounded-lg border"
      style={{
        background: 'color-mix(in srgb, var(--color-error) 8%, transparent)',
        borderColor: 'color-mix(in srgb, var(--color-error) 25%, transparent)',
      }}
    >
      <AlertTriangle size={18} aria-hidden="true" className="shrink-0 mt-0.5 text-[var(--color-error)]" />
      <div className="flex-1 min-w-0">
        {ehTecnico(msg) ? (
          <>
            <p className="text-sm">Algo deu errado ao ler os dados do painel. Tente de novo.</p>
            <Detalhes><p className="break-words">{msg}</p></Detalhes>
          </>
        ) : (
          <p className="text-sm break-words">{msg}</p>
        )}
        {botao}
      </div>
    </div>
  );
}
