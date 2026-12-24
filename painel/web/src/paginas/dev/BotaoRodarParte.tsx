import { useId, useState } from 'react';
import { Play } from 'lucide-react';
import { Botao, Dialogo } from '../../componentes';
import { AvisoProblema } from './AvisoProblema';
import { pedidoRodarParte } from './logica';
import { useRodar } from './useRodar';
import type { Acao } from '../../api/tipos';

interface Props {
  fase: string;
  parte: string;
  acao: Acao | undefined;
  /** Pre-requisito aberto: desliga o botao e aparece escrito ao lado. */
  bloqueio?: string;
  nota?: string;
}

/** "Rodar Parte": abre a confirmacao em palavras simples e so depois envia. */
export function BotaoRodarParte({ fase, parte, acao, bloqueio, nota }: Props) {
  const idAviso = useId();
  const aviso = bloqueio ?? nota;
  const [aberto, setAberto] = useState(false);
  const { rodar, enviando, problema, limpar } = useRodar(() => setAberto(false));
  const fechar = () => {
    limpar();
    setAberto(false);
  };
  return (
    <>
      {aviso && (
        <span id={idAviso} className="text-xs text-[var(--color-text-secondary)] break-words">
          {aviso}
        </span>
      )}
      <Botao
        variante="secundario"
        className="h-8 max-md:min-h-11"
        icone={<Play size={14} aria-hidden="true" />}
        disabled={!acao || !!bloqueio}
        aria-describedby={aviso ? idAviso : undefined}
        title={acao ? undefined : 'Esta ação não está disponível agora.'}
        onClick={() => setAberto(true)}
      >
        Rodar Parte
      </Botao>
      <Dialogo
        aberto={aberto}
        titulo={`Rodar a Parte ${parte} da Fase ${fase}?`}
        textoConfirmar="Rodar agora"
        enviando={enviando}
        aoFechar={fechar}
        aoConfirmar={() => rodar(pedidoRodarParte(fase, parte))}
      >
        <p>Uma sessão do Claude vai trabalhar no código desta Parte, sozinha, em segundo plano.</p>
        <p>Se ela precisar de você, o painel avisa. Você pode acompanhar tudo na tela da execução.</p>
        <AvisoProblema problema={problema} />
      </Dialogo>
    </>
  );
}
