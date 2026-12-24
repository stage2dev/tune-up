// Abas que sao links de verdade (cada uma tem o seu endereco). Para abas dentro de uma pagina, use Abas.
import { NavLink } from 'react-router';
import { SeloAlertas } from './SeloAlertas';

export interface AbaDePagina {
  para: string;
  rotulo: string;
  alertas?: number;
}

export function AbasDePagina({ nome, abas }: { nome: string; abas: AbaDePagina[] }) {
  return (
    <nav aria-label={nome} className="mx-auto w-full max-w-5xl px-4 pt-2 md:px-6">
      {/* quebra em linhas: no celular nenhuma aba fica fora da vista */}
      <div className="flex flex-wrap sm:gap-x-1 border-b border-[var(--color-border)]">
        {abas.map((a) => (
          <NavLink
            key={a.para}
            to={a.para}
            className={({ isActive }) =>
              `flex items-center gap-1.5 min-h-10 px-2 sm:px-3 text-sm border-b-2 -mb-px transition-colors ${
                isActive
                  ? 'border-[var(--color-accent)] text-[var(--color-text)] font-medium'
                  : 'border-transparent text-[var(--color-text-secondary)] hover:text-[var(--color-text)]'
              }`
            }
          >
            {a.rotulo}
            <SeloAlertas total={a.alertas} />
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
