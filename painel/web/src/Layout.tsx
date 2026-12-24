// Adaptado de OpenJarvis (Apache-2.0), frontend/src/components/Layout.tsx e components/Sidebar/Sidebar.tsx; alterado
// (sem zustand/API deles; menu em gaveta no celular; navegacao do painel tune-up)
import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { Blocks, Home, ListChecks, Menu, X, Zap, type LucideIcon } from 'lucide-react';
import { useEstado, useExecucoes, useModulos, useSessao } from './api/ganchos';
import { nomeDoProjeto } from './api/projeto';
import { AbasDePagina, type AbaDePagina } from './componentes/AbasDePagina';
import { SeloAlertas } from './componentes/SeloAlertas';
import { BotaoTema } from './tema/BotaoTema';
import { useAvisoDeFim } from './componentes/useAvisoDeFim';
import { juntarPrecisa, lerEstado } from './paginas/dev/logica';
import { lugarDoCaminho, type Lugar } from './lugares';

const ITENS: { lugar: Lugar; para: string; rotulo: string; icone: LucideIcon }[] = [
  { lugar: 'inicio', para: '/', rotulo: 'Início', icone: Home },
  { lugar: 'trabalho', para: '/fases', rotulo: 'Trabalho', icone: ListChecks },
  { lugar: 'extras', para: '/modulos', rotulo: 'Extras', icone: Blocks },
];

const ABAS_TRABALHO: AbaDePagina[] = [
  { para: '/fases', rotulo: 'Fases' },
  { para: '/execucoes', rotulo: 'Execuções' },
  { para: '/agentes', rotulo: 'Agentes' },
  { para: '/acompanhamento', rotulo: 'Acompanhamento' },
];

/** Nome do projeto; com erro e sem nunca ter lido, nenhum (nao troca para o nome padrao). */
function useNome(): string {
  const estado = useEstado();
  const semServidor = useSessao().isError;
  return !estado.data && (semServidor || estado.isError || estado.errorUpdatedAt > 0) ? '' : nomeDoProjeto(estado.data);
}

/** Quantas coisas esperam o dono; so conta depois que as duas respostas chegaram: numero pela metade nao. */
function useEsperando(): number {
  const estado = useEstado();
  const execucoes = useExecucoes();
  return estado.isPending || execucoes.isPending
    ? 0
    : juntarPrecisa(lerEstado(estado.data).estado?.precisa_de_voce ?? [], execucoes.data ?? []).length;
}

function Navegacao({ aoEscolher }: { aoEscolher?: () => void }) {
  const { pathname } = useLocation();
  const modulos = useModulos();
  const atual = lugarDoCaminho(pathname);
  const nomeMenu = useNome();
  const esperando = useEsperando();
  const alertas = (modulos.data?.modulos ?? []).reduce((soma, m) => soma + (m.alertas ?? 0), 0);
  return (
    <>
      <div className="flex items-center gap-2 px-4 h-14 shrink-0">
        <span className="grid place-items-center w-8 h-8 rounded-lg bg-[var(--color-accent)] text-[var(--color-on-accent)]">
          <Zap size={16} aria-hidden="true" />
        </span>
        <div className="min-w-0 leading-tight">
          <p className="text-sm font-semibold truncate">{nomeMenu}</p>
          <p className="text-xs text-[var(--color-text-secondary)] truncate">Painel</p>
        </div>
      </div>
      <nav aria-label="Principal" className="flex-1 overflow-y-auto px-2 py-2 grid gap-0.5 content-start">
        {ITENS.map(({ lugar, para, rotulo, icone: Icone }) => (
          <Link
            key={para}
            to={para}
            onClick={aoEscolher}
            aria-current={atual !== lugar ? undefined : pathname === para ? 'page' : 'true'}
            className={`relative flex items-center gap-3 px-3 py-2 max-md:min-h-11 rounded-lg text-sm transition-colors ${
              atual === lugar
                ? 'bg-[var(--color-accent-subtle)] text-[var(--color-accent)] font-medium before:content-[""] before:absolute before:left-0 before:top-2 before:bottom-2 before:w-0.5 before:rounded-full before:bg-[var(--color-accent)]'
                : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-tertiary)] hover:text-[var(--color-text)]'
            }`}
          >
            <Icone size={16} aria-hidden="true" />
            <span className="flex-1 min-w-0 truncate">{rotulo}</span>
            {lugar === 'inicio' && <SeloAlertas total={esperando} um="esperando você" varios="esperando você" />}
            {lugar === 'extras' && <SeloAlertas total={alertas} />}
          </Link>
        ))}
      </nav>
      <div className="px-2 py-3 border-t border-[var(--color-border)]">
        <BotaoTema />
      </div>
    </>
  );
}

function AbasDoLugar() {
  const lugar = lugarDoCaminho(useLocation().pathname);
  const modulos = useModulos();
  if (lugar === 'inicio') return null;
  if (lugar === 'trabalho') return <AbasDePagina nome="Trabalho" abas={ABAS_TRABALHO} />;
  const extras = (modulos.data?.modulos ?? []).map((m) => ({
    para: `/m/${encodeURIComponent(m.id)}`,
    rotulo: m.titulo,
    alertas: m.alertas,
  }));
  return <AbasDePagina nome="Extras" abas={[{ para: '/modulos', rotulo: 'Módulos' }, ...extras]} />;
}

export function Layout() {
  const [aberto, setAberto] = useState(false);
  const { pathname } = useLocation();
  const sessao = useSessao();
  const esperando = useEsperando();
  const consultas = useQueryClient();
  useAvisoDeFim();

  const nome = useNome();
  useEffect(() => {
    document.title = `Painel ${nome}`.trim();
  }, [nome]);
  useEffect(() => setAberto(false), [pathname]);
  useEffect(() => {
    if (!aberto) return;
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && setAberto(false);
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [aberto]);

  const lateral =
    'flex flex-col bg-[var(--color-sidebar)] backdrop-blur-[20px] border-r border-[var(--color-border)]';

  return (
    <div className="flex h-full w-full overflow-hidden relative">
      <div className="hud-backdrop" aria-hidden="true" />

      {/* barra fixa no computador */}
      <aside className={`${lateral} hidden md:flex w-[var(--sidebar-width)] shrink-0 relative z-10`}>
        <Navegacao />
      </aside>

      {/* gaveta no celular */}
      {aberto && (
        <div className="md:hidden fixed inset-0 z-30">
          <div className="absolute inset-0 bg-black/40" onClick={() => setAberto(false)} aria-hidden="true" />
          <aside className={`${lateral} absolute inset-y-0 left-0 w-[min(80vw,280px)] bg-[var(--color-surface)]`} aria-label="Menu">
            <button
              type="button"
              onClick={() => setAberto(false)}
              aria-label="Fechar menu"
              className="absolute top-3 right-3 p-1.5 rounded text-[var(--color-text-secondary)]"
            >
              <X size={18} aria-hidden="true" />
            </button>
            <Navegacao aoEscolher={() => setAberto(false)} />
          </aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0 relative z-10">
        <header className="md:hidden flex items-center gap-2 px-3 h-12 shrink-0 border-b border-[var(--color-border)] bg-[var(--color-sidebar)] backdrop-blur-[20px]">
          <button
            type="button"
            onClick={() => setAberto(true)}
            aria-label="Abrir menu"
            aria-expanded={aberto}
            className="p-2 -ml-1 rounded text-[var(--color-text-secondary)]"
          >
            <Menu size={20} aria-hidden="true" />
          </button>
          <SeloAlertas total={esperando} um="esperando você" varios="esperando você" />
          <span className="text-sm font-semibold">{nome}</span>
        </header>

        {/* aviso de servidor fora do ar: so depois de a tentativa falhar */}
        {sessao.isError && (
          <div
            role="alert"
            className="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2 text-sm shrink-0"
            style={{
              background: 'color-mix(in srgb, var(--color-error) 8%, transparent)',
              borderBottom: '1px solid color-mix(in srgb, var(--color-error) 15%, transparent)',
            }}
          >
            <span className="w-1.5 h-1.5 rounded-full shrink-0 bg-[var(--color-error)]" aria-hidden="true" />
            <span className="flex-1">Não consegui falar com o painel. Ele está ligado?</span>
            <button type="button" onClick={() => void consultas.refetchQueries({ type: 'active' })} className="underline text-[var(--color-accent)] shrink-0">
              Tentar de novo
            </button>
          </div>
        )}

        <main className="flex-1 min-h-0 overflow-y-auto">
          <AbasDoLugar />
          <Outlet />
        </main>
      </div>
    </div>
  );
}
