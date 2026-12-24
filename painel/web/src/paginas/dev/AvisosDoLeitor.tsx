import { AvisosTecnicos, Detalhes } from '../../componentes';
import type { Estado } from './tipos';

/** Avisos do estado, separados por onde nascem (o servidor diz); sem essa marca (servidor antigo), tudo e dos planos. */
export function AvisosDoLeitor({ estado }: { estado: Pick<Estado, 'avisos' | 'avisos_config' | 'avisos_padrao'> }) {
  const { avisos, avisos_config: config = [], avisos_padrao: padrao = [] } = estado;
  return (
    <>
      <AvisosTecnicos frase="Não entendi tudo nos planos: alguma Fase ou Parte pode aparecer incompleta." avisos={avisos.filter((a) => !config.includes(a))} />
      <AvisosTecnicos frase="Há um problema na configuração do painel." avisos={config.filter((a) => !padrao.includes(a))} />
      {padrao.length > 0 && (
        <Detalhes resumo="detalhes da configuração">
          {padrao.map((a) => <p key={a} className="break-words">{a}</p>)}
        </Detalhes>
      )}
    </>
  );
}
