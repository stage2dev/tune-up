// Blocos do Inicio, embaixo da caixa de pedido: precisa de voce, andando agora e pronto hoje.
// Bloco sem nada para mostrar nao aparece.
import { Link } from 'react-router';
import { ArrowRight } from 'lucide-react';
import { MSG_SEM_SERVIDOR } from '../api/cliente';
import { useEstado, useExecucoes } from '../api/ganchos';
import type { Execucao } from '../api/tipos';
import { Botao, Cartao, Erro, EsqueletoPagina, EstadoVazio, Selo } from '../componentes';
import { AvisosDoLeitor } from './dev/AvisosDoLeitor';
import { juntarPrecisa, lerEstado } from './dev/logica';
import { comecoDoPedido, destinoDaExecucao, grupoDe, GRUPO_CHAT } from './chat/logica';
import { partesEsperando, prontasHoje } from './logicaInicio';

const botao =
  'inline-flex items-center gap-1.5 h-10 px-3.5 rounded-lg bg-[var(--color-accent)] text-[var(--color-on-accent)] text-sm font-medium hover:bg-[var(--color-accent-hover)]';

const hora = (iso: string): string => {
  const t = Date.parse(iso);
  return Number.isNaN(t) ? '' : new Date(t).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
};

function Linha({ e }: { e: Execucao }) {
  const onde = [e.fase && `Fase ${e.fase}`, e.parte && `Parte ${e.parte}`].filter(Boolean).join(', ');
  return (
    <li>
      <Link to={destinoDaExecucao(e)} className="flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-[var(--color-bg-tertiary)]">
        <span className="flex-1 min-w-0">
          <span className="block text-sm font-medium break-words">{comecoDoPedido(e.params?.pedido) || e.titulo}</span>
          <span className="block text-xs text-[var(--color-text-secondary)]">{[onde, `começou às ${hora(e.iniciada_em)}`].filter(Boolean).join(' · ')}</span>
        </span>
        <Selo estado={e.estado} />
      </Link>
    </li>
  );
}

export default function Inicio({ aoPedir }: { aoPedir?: () => void }) {
  const estado = useEstado();
  const execucoes = useExecucoes();

  // sem dados, cada recarga volta para "pending" e apaga o erro: a falha ja vista continua valendo
  const semEstado = !estado.data && estado.errorUpdatedAt > 0;
  const semExecucoes = !execucoes.data && execucoes.errorUpdatedAt > 0;
  if ((estado.isPending && !semEstado) || (execucoes.isPending && !semExecucoes)) return <EsqueletoPagina cartoes={2} />;

  const lido = estado.data ? lerEstado(estado.data) : {};
  const e = lido.estado;
  const erroEstado = estado.isError || semEstado ? (estado.error ?? new Error('Não consegui ver os planos agora.')) : lido.erro ? new Error(lido.erro) : null;
  const exec = execucoes.data ?? [];
  const precisa = juntarPrecisa(e?.precisa_de_voce ?? [], exec);
  const rodando = exec.filter((x) => x.estado === 'rodando');
  const esperando = partesEsperando(e?.fases ?? [], rodando);
  const prontas = prontasHoje(exec, Date.now());
  const prsAbertas = (e?.prs ?? []).filter((p) => p.estado === 'OPEN');

  return (
    <>
      {erroEstado && <Erro erro={erroEstado} aoTentar={() => (void estado.refetch(), void execucoes.refetch())} />}
      {/* sem servidor as duas leituras caem juntas: um aviso so */}
      {(execucoes.isError || semExecucoes) && erroEstado?.message !== MSG_SEM_SERVIDOR && (
        <Erro erro={new Error('Não consegui ver as execuções agora. O que está rodando pode não aparecer aqui.')} aoTentar={() => void execucoes.refetch()} />
      )}

      {precisa.length > 0 && (
        <Cartao titulo="Precisa de você">
          <ul className="grid grid-cols-1 gap-2">
            {precisa.map((p) => {
              const x = exec.find((v) => p.chave === `exec-${v.id}`);
              return (
                <li
                  key={p.chave}
                  className="grid gap-2 justify-items-start rounded-lg border p-3"
                  style={{ borderColor: 'color-mix(in srgb, var(--color-attention) 40%, transparent)', background: 'var(--color-attention-subtle)' }}
                >
                  <div className="min-w-0 max-w-full">
                    <p className="text-sm font-medium break-words">{p.titulo}</p>
                    <p className="text-sm text-[var(--color-text-secondary)] break-words">{p.texto}</p>
                  </div>
                  {/* so a conversa tem caixa para responder; o resto abre onde esta */}
                  <Link to={x ? destinoDaExecucao(x) : (p.para ?? '/fases')} className={botao}>
                    {x && grupoDe(x) === GRUPO_CHAT ? 'Responder' : 'Abrir'}
                    <ArrowRight size={14} aria-hidden="true" />
                  </Link>
                </li>
              );
            })}
          </ul>
        </Cartao>
      )}

      {rodando.length > 0 && (
        <Cartao titulo="Andando agora">
          <ul className="grid grid-cols-1 gap-1">
            {rodando.map((x) => <Linha key={x.id} e={x} />)}
            {esperando.map((p) => (
              <li key={`${p.fase}-${p.parte}`}>
                <Link to="/fases" className="flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-[var(--color-bg-tertiary)]">
                  <span className="flex-1 min-w-0 text-sm font-medium">{`Fase ${p.fase}, Parte ${p.parte}`}</span>
                  <Selo estado="todo" rotulo={p.motivo} />
                </Link>
              </li>
            ))}
          </ul>
        </Cartao>
      )}

      {prontas.length > 0 && (
        <Cartao titulo="Pronto hoje">
          <ul className="grid grid-cols-1 gap-1">{prontas.map((x) => <Linha key={x.id} e={x} />)}</ul>
        </Cartao>
      )}

      {prsAbertas.length > 0 && (
        <Cartao titulo={`PRs abertas (${prsAbertas.length})`}>
          <ul className="grid grid-cols-1 gap-1 text-sm">
            {prsAbertas.map((p) => (
              <li key={p.numero} className="break-words">
                {p.url ? (
                  <a className="underline text-[var(--color-accent)]" href={p.url} target="_blank" rel="noreferrer noopener">
                    #{p.numero}
                  </a>
                ) : (
                  <span>#{p.numero}</span>
                )}{' '}
                {p.titulo}
              </li>
            ))}
          </ul>
        </Cartao>
      )}

      {aoPedir && e && !erroEstado && !execucoes.isError && !semExecucoes && e.fases.length + exec.length + precisa.length + prsAbertas.length === 0 && (
        <EstadoVazio titulo="Nada por aqui ainda" texto="Faça o primeiro pedido: o que o Claude estiver fazendo aparece aqui embaixo.">
          <Botao onClick={aoPedir}>Escrever o primeiro pedido</Botao>
        </EstadoVazio>
      )}

      {e && <AvisosDoLeitor avisos={e.avisos} />}
    </>
  );
}
