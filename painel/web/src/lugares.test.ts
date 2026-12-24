import { describe, expect, it } from 'vitest';
import { lugarDoCaminho } from './lugares';

describe('lugarDoCaminho', () => {
  it.each([
    ['/', 'inicio'], ['/resumo', 'inicio'], ['/conversa/ab12', 'inicio'],
    ['/fases', 'trabalho'], ['/execucoes', 'trabalho'], ['/execucoes/x', 'trabalho'], ['/agentes', 'trabalho'], ['/acompanhamento', 'trabalho'],
    ['/modulos', 'extras'], ['/m/vendas', 'extras'],
  ])('%s -> %s', (caminho, lugar) => expect(lugarDoCaminho(caminho)).toBe(lugar));
});
