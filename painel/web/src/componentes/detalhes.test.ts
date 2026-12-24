import { describe, expect, it } from 'vitest';
import { ehTecnico } from './Detalhes';

describe('ehTecnico', () => {
  it('erro de programa', () => {
    for (const t of ['[Errno 2] No such file', 'FileNotFoundError', 'guarda.py info falhou', 'não consegui ler /a/b/c.md', 'C:\\a\\b\\x']) expect(ehTecnico(t)).toBe(true);
  });
  it('frase para o dono passa direto', () => {
    for (const t of ['A sessão ainda está subindo. Tente de novo em alguns segundos.', 'Não consegui falar com o painel. Ele está ligado?', 'Já está rodando a Parte B.']) expect(ehTecnico(t)).toBe(false);
  });
});
