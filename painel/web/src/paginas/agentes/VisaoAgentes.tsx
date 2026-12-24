// Parte da tela que so desenha (sem busca): resumo + arvore de sessoes. Testada em render.test.ts.
import type { RespostaAgentes } from '../../api/agentes';
import { Link } from 'react-router';
import { AvisosTecnicos, EstadoVazio } from '../../componentes';
import { estadoDoCusto, type ContextoCusto } from '../../api/custo';
import { CartaoSessao, type Recolhimento } from './CartaoSessao';
import { resumir } from './logica';
import { FaixaResumo } from './Resumo';

export function AvisosAgentes({ avisos }: { avisos: string[] }) {
  return <AvisosTecnicos frase="Não consegui ler tudo: algum ajudante ou número pode estar faltando." avisos={avisos} />;
}

export function VisaoAgentes({ dados, agora, rec, todos, custo }: { dados: RespostaAgentes; agora: number; rec: Recolhimento; todos: boolean; custo?: ContextoCusto }) {
  if (dados.sessoes.length === 0) {
    return (
      <div className="grid gap-3">
        <AvisosAgentes avisos={dados.avisos} />
        <EstadoVazio
          titulo="Nenhuma sessão do Claude neste projeto agora"
          texto={
            todos
              ? 'Quando você abrir o Claude nesta pasta, ou o painel colocar uma Parte para rodar, ela aparece aqui sozinha.'
              : 'Quando você abrir o Claude nesta pasta, ou o painel colocar uma Parte para rodar, ela aparece aqui sozinha. Para ver as que já pararam, escolha "Todos".'
          }
        >
          <Link to="/" className="inline-flex items-center min-h-10 text-sm underline text-[var(--color-accent)]">Fazer um pedido</Link>
        </EstadoVazio>
      </div>
    );
  }
  return (
    <div className="grid gap-4">
      <FaixaResumo r={resumir(dados.sessoes)} />
      <AvisosAgentes avisos={dados.avisos} />
      <div className="grid gap-3">
        {dados.sessoes.map((s) => <CartaoSessao key={s.id} s={s} agora={agora} rec={rec} custo={custo && estadoDoCusto(s.sessao_id, custo)} />)}
      </div>
    </div>
  );
}
