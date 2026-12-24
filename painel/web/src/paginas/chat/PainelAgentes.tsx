// "Quem esta trabalhando" da conversa aberta: GET /api/agentes?sessao=<id>&todos=1.
// Atualiza a cada 3 s enquanto a conversa roda; quando para, busca uma ultima vez e fica o retrato final.
import { useEffect, useRef } from 'react';
import { Bot } from 'lucide-react';
import { useAgentesDaSessao } from '../../api/agentes';
import { useExecucoes } from '../../api/ganchos';
import { AvisosTecnicos, Detalhes, Erro, Esqueleto, Selo } from '../../componentes';
import { useAgora } from '../dev/useAgora';
import { NoAgente } from '../agentes/NoAgente';
import { ChipModelo, MedidorEsforco, PontoAgente } from '../agentes/pecas';
import { plural, seloSessao } from '../agentes/logica';
import '../agentes/agentes.css';
import { itensDoPainel, sessaoDaConversa } from './agentesChat';

export function PainelAgentes({ id }: { id: string }) {
  const execs = useExecucoes();
  const exec = execs.data?.find((e) => e.id === id);
  const ativa = exec ? exec.estado === 'rodando' || exec.estado === 'precisa_de_voce' : false;
  const q = useAgentesDaSessao(id, ativa);
  const agora = useAgora(ativa);

  // Acabou de parar: uma busca final para o retrato ficar certo.
  const antes = useRef(ativa);
  const refazer = q.refetch;
  useEffect(() => {
    if (antes.current && !ativa) void refazer();
    antes.current = ativa;
  }, [ativa, refazer]);

  if (q.isPending) {
    return (
      <div role="status" aria-label="Carregando quem está trabalhando" className="grid gap-2">
        <span className="sr-only">Carregando…</span>
        <Esqueleto className="h-4 w-1/2" />
        <Esqueleto className="h-14 w-full" />
        <Esqueleto className="h-14 w-full" />
      </div>
    );
  }
  if (q.isError) {
    return (
      <div className="grid gap-2">
        <p className="text-xs text-[var(--color-text-secondary)]">Não consegui ver quem está trabalhando.</p>
        <Erro erro={q.error} aoTentar={() => void q.refetch()} />
      </div>
    );
  }

  const s = sessaoDaConversa(q.data, id);
  const itens = itensDoPainel(s);
  return (
    <div className="grid gap-3 content-start">
      <h2 className="text-sm font-semibold flex items-center gap-2">
        <Bot size={16} aria-hidden="true" className="text-[var(--color-accent)]" />
        Quem está trabalhando
      </h2>
      {s ? (
        <div className="rounded-lg border border-[var(--color-border)] p-2.5 grid gap-1.5">
          <div className="flex items-center gap-2 min-w-0">
            <PontoAgente rodando={s.estado === 'rodando'} />
            <p className="flex-1 min-w-0 text-sm font-medium truncate">Claude principal</p>
            <Selo estado={s.estado} {...seloSessao(s.estado)} />
          </div>
          <Detalhes>
            <div className="flex flex-wrap items-center gap-2">
              <ChipModelo modelo={s.modelo} />
              <MedidorEsforco esforco={s.esforco} />
            </div>
          </Detalhes>
        </div>
      ) : (
        <p className="text-xs text-[var(--color-text-secondary)]">A sessão ainda não apareceu. Isso é normal nos primeiros segundos.</p>
      )}
      {s && itens.total === 0 && <p className="text-xs text-[var(--color-text-secondary)]">Só o Claude principal está trabalhando.</p>}
      {itens.total > 0 && (
        <p className="text-xs text-[var(--color-text-secondary)]" aria-live="polite">
          {plural(itens.total, 'ajudante', 'ajudantes')}
          {itens.ativos > 0 ? ` · ${itens.ativos} trabalhando agora` : ''}
        </p>
      )}
      {itens.blocos.map((b) => (
        <div key={b.chave} className="grid gap-1">
          {b.titulo && <p className="text-xs font-semibold text-[var(--color-text-secondary)]">{b.titulo}</p>}
          {b.fases.map((f, i) => (
            <div key={f.fase ?? i} className="grid gap-0.5">
              {f.fase && <p className="text-xs uppercase tracking-wide text-[var(--color-text-tertiary)]">{f.fase}</p>}
              <ul className="ag-arvore">
                {f.arvore.map((n) => <NoAgente key={n.agente.id} no={n} agora={agora} />)}
              </ul>
            </div>
          ))}
        </div>
      ))}
      <AvisosTecnicos frase="Não consegui ler tudo: algum ajudante pode estar faltando." avisos={q.data?.avisos ?? []} />
    </div>
  );
}
