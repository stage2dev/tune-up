// Os tres lugares do menu: a qual deles um endereco pertence.
export type Lugar = 'inicio' | 'trabalho' | 'extras';

const TRABALHO = ['fases', 'execucoes', 'agentes', 'acompanhamento'];

export function lugarDoCaminho(caminho: string): Lugar {
  const raiz = caminho.split('/')[1] ?? '';
  if (TRABALHO.includes(raiz)) return 'trabalho';
  if (raiz === 'modulos' || raiz === 'm') return 'extras';
  return 'inicio';
}
