import { AvisosTecnicos } from '../../componentes';

/** Avisos do leitor dos planos: recolhidos, porque podem ser dezenas. */
export function AvisosDoLeitor({ avisos }: { avisos: string[] }) {
  return <AvisosTecnicos frase="Não entendi tudo nos planos: alguma Fase ou Parte pode aparecer incompleta." avisos={avisos} />;
}
