import { useEffect, useRef } from 'react';
import { ExternalLink, GitPullRequest } from 'lucide-react';
import { Link, useLocation } from 'react-router';
import { Cartao, Selo } from '../../componentes';
import type { Acao, Execucao } from '../../api/tipos';
import { BotaoRodarParte } from './BotaoRodarParte';
import { ancoraDaParte, contarPartes, itemTemAchado, lerPrerequisito, parteAberta, SELO_PARTE, textoVolta, tituloEmPortugues } from './logica';
import type { Fase, Parte } from './tipos';

function PR({ pr }: { pr: NonNullable<Parte['pr']> }) {
  const rotulo = `PR #${pr.numero} · ${pr.estado === 'MERGED' ? 'mergeada' : pr.estado === 'OPEN' ? 'aberta' : pr.estado === 'CLOSED' ? 'fechada' : 'citada'}`;
  const cls = 'inline-flex items-center gap-1 text-xs text-[var(--color-accent)]';
  return pr.url ? (
    <a className={`${cls} underline`} href={pr.url} target="_blank" rel="noreferrer noopener">
      <GitPullRequest size={12} aria-hidden="true" />
      {rotulo}
      <ExternalLink size={10} aria-hidden="true" />
    </a>
  ) : (
    <span className={cls}>
      <GitPullRequest size={12} aria-hidden="true" />
      {rotulo}
    </span>
  );
}

function Precisa({ itens, comParte }: { itens: Fase['precisa']; comParte?: boolean }) {
  if (itens.length === 0) return null;
  return (
    <ul className="grid grid-cols-1 gap-1 text-xs">
      {itens.map((q) => (
        <li key={q.linha} className="text-[var(--color-attention-text)] break-words">
          Precisa de você{comParte && q.parte ? ` (Parte ${q.parte})` : ''}: <span className="text-[var(--color-text)]">{q.texto}</span>
        </li>
      ))}
    </ul>
  );
}

// uma navegacao foca a linha uma vez so: recarregar os dados ou filtrar a lista nao rouba o foco de novo
let focado = '';

function LinhaParte({ fase, parte, acao, execucao }: { fase: Fase; parte: Parte; acao?: Acao; execucao?: Execucao }) {
  const selo = SELO_PARTE[parte.status] ?? SELO_PARTE.pendente;
  const achados = parte.itens.filter(itemTemAchado);
  const ancora = ancoraDaParte(fase.numero, parte.id);
  const { hash, key } = useLocation();
  const linha = useRef<HTMLLIElement>(null);
  useEffect(() => {
    if (hash !== `#${ancora}` || focado === `${key}${hash}`) return;
    focado = `${key}${hash}`;
    const calmo = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    linha.current?.scrollIntoView?.({ block: 'center', behavior: calmo ? 'auto' : 'smooth' });
    linha.current?.focus({ preventScroll: true });
  }, [hash, key, ancora]);
  return (
    <li
      id={ancora}
      ref={linha}
      tabIndex={-1}
      className="rounded-lg border border-[var(--color-border)] p-3 grid grid-cols-1 gap-2 focus:outline-2 focus:outline-[var(--color-accent)]"
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm font-semibold">Parte {parte.id}</span>
        <Selo estado={parte.status} rotulo={selo.rotulo} tom={selo.tom} />
        {parte.parcial && <Selo estado="parcial" rotulo="Só uma parte feita" tom="atencao" />}
        {parte.itens_plano && <span className="text-xs text-[var(--color-text-secondary)]">itens {parte.itens_plano}</span>}
        <span className="flex-1" />
        {execucao && (
          <Link className="text-xs underline text-[var(--color-accent)]" to={`/execucoes/${encodeURIComponent(execucao.id)}`}>
            Ver execução
          </Link>
        )}
        {parteAberta(parte) && <BotaoRodarParte fase={fase.numero} parte={parte.id} acao={acao} {...lerPrerequisito(parte.prerequisito, fase.partes, parte.id, fase.numero)} />}
      </div>
      <Precisa itens={fase.precisa.filter((q) => q.parte === parte.id)} />
      {parte.pr && <PR pr={parte.pr} />}
      {achados.length > 0 && (
        <ul className="grid grid-cols-1 gap-1 text-xs text-[var(--color-text-secondary)]" aria-label={`Achados da Parte ${parte.id}`}>
          {achados.map((i) => (
            <li key={i.id}>
              <span className="font-medium text-[var(--color-text)]">{i.id}</span> · {i.voltas.map(textoVolta).join(' → ')}
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}

interface Props {
  fase: Fase;
  acaoRodar?: Acao;
  execucoes: Execucao[];
}

export function FaseCartao({ fase, acaoRodar, execucoes }: Props) {
  const { fechadas, total } = contarPartes(fase);
  const ativa = (p: Parte) => execucoes.find((e) => e.fase === fase.numero && e.parte === p.id && (e.estado === 'rodando' || e.estado === 'precisa_de_voce'));
  return (
    <Cartao
      como="article"
      titulo={fase.titulo ? tituloEmPortugues(fase.titulo) : `Fase ${fase.numero}`}
      acao={
        fase.acompanhada ? (
          <span className="text-xs text-[var(--color-text-secondary)] whitespace-nowrap">
            {fechadas}/{total} Partes
          </span>
        ) : undefined
      }
    >
      {!fase.acompanhada ? (
        <p className="text-sm text-[var(--color-text-secondary)]">Esta fase não tem arquivo de progresso.</p>
      ) : (
        <>
          {total > 0 && (
            <div className="h-1.5 rounded-full bg-[var(--color-bg-tertiary)] mb-3" role="img" aria-label={`${fechadas} de ${total} Partes fechadas`}>
              <div className="h-full rounded-full bg-[var(--color-success)]" style={{ width: `${(fechadas / total) * 100}%` }} />
            </div>
          )}
          {fase.partes.length === 0 ? (
            <p className="text-sm text-[var(--color-text-secondary)]">Nenhuma Parte listada ainda.</p>
          ) : (
            <ul className="grid grid-cols-1 gap-2">
              {fase.partes.map((p) => (
                <LinhaParte key={p.id} fase={fase} parte={p} acao={acaoRodar} execucao={ativa(p)} />
              ))}
            </ul>
          )}
          <div className="mt-3 empty:hidden">
            <Precisa comParte itens={fase.precisa.filter((q) => !fase.partes.some((p) => p.id === q.parte))} />
          </div>
        </>
      )}
    </Cartao>
  );
}
