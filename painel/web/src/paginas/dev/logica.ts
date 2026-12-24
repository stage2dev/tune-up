// Funcoes puras das telas de desenvolvimento (sem React), testadas em logica.test.ts.
import { apiPost, ErroApi } from '../../api/cliente';
import type { Execucao, EventoExecucao, ResumoModulo } from '../../api/tipos';
import { comecoDoPedido, grupoDe, GRUPO_CHAT } from '../chat/logica';
import type { Estado, Fase, ItemRevisado, Parte, Pendencia, StatusParte } from './tipos';

// ---------------------------------------------------------------- estado
/** /api/estado pode vir como {erro, avisos} com status 200. */
export function lerEstado(dado: unknown): { estado?: Estado; erro?: string } {
  const d = (dado ?? {}) as Record<string, unknown>;
  if (typeof d.erro === 'string') return { erro: d.erro };
  if (!d.resumo || !Array.isArray(d.fases)) return { erro: 'O painel mandou um estado que não entendi.' };
  return { estado: d as unknown as Estado };
}

const num = (f: Fase): number => {
  const n = parseInt(f.numero, 10);
  return Number.isNaN(n) ? -1 : n;
};

/** Mais novas primeiro. */
export function ordenarFases(fases: Fase[]): Fase[] {
  return [...fases].sort((a, b) => num(b) - num(a) || b.numero.localeCompare(a.numero));
}

export function faseFechada(f: Fase): boolean {
  return f.acompanhada && f.partes.length > 0 && f.partes.every((p) => p.status === 'fechada');
}

export function contarPartes(f: Fase): { fechadas: number; total: number } {
  return { fechadas: f.partes.filter((p) => p.status === 'fechada').length, total: f.partes.length };
}

const limpar = (s: string): string =>
  s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .trim();

/** Busca por numero ("187", "fase 187") ou por pedaco do nome. */
export function casaBusca(f: Fase, busca: string): boolean {
  const q = limpar(busca).replace(/^fase\s*/, '');
  if (!q) return true;
  if (/^\d+$/.test(q) && f.numero.replace(/^0+/, '').startsWith(q.replace(/^0+/, ''))) return true;
  return limpar(`${f.numero} ${f.titulo ?? ''} ${f.slug}`).includes(q);
}

export interface Grupos {
  abertas: Fase[];
  fechadas: Fase[];
  semAcompanhamento: Fase[];
}

export function agrupar(fases: Fase[], busca: string): Grupos {
  const g: Grupos = { abertas: [], fechadas: [], semAcompanhamento: [] };
  for (const f of ordenarFases(fases)) {
    if (!casaBusca(f, busca)) continue;
    if (!f.acompanhada) g.semAcompanhamento.push(f);
    else if (faseFechada(f)) g.fechadas.push(f);
    else g.abertas.push(f);
  }
  return g;
}

/** Plano escrito em ingles: "Phase 001" / "Part A" aparecem como "Fase" / "Parte"; o resto do texto fica igual. */
export const tituloEmPortugues = (t: string): string => t.replace(/^Phase(?=\s+\d)/, 'Fase').replace(/^Part(?=\s+[A-Z0-9]\b)/, 'Parte');

export const SELO_PARTE: Record<StatusParte, { rotulo: string; tom: 'ok' | 'atencao' | 'destaque' | 'neutro' }> = {
  fechada: { rotulo: 'Fechada', tom: 'ok' },
  precisa_de_voce: { rotulo: 'Precisa de você', tom: 'atencao' },
  rodando: { rotulo: 'Rodando', tom: 'destaque' },
  pendente: { rotulo: 'Ainda não feita', tom: 'neutro' },
};

export function textoVolta(v: { volta: number | null; critico: number; alto: number }): string {
  const nome = v.volta === null ? 'Revisão' : `Volta ${v.volta}`;
  const achados: string[] = [];
  if (v.critico) achados.push(`${v.critico} crítico${v.critico > 1 ? 's' : ''}`);
  if (v.alto) achados.push(`${v.alto} alto${v.alto > 1 ? 's' : ''}`);
  return `${nome}: ${achados.length ? achados.join(' e ') : 'sem achado'}`;
}

export function itemTemAchado(i: ItemRevisado): boolean {
  return i.voltas.some((v) => v.critico > 0 || v.alto > 0);
}

export function parteAberta(p: Pick<Parte, 'status'>): boolean {
  return p.status !== 'fechada';
}

// Ids de Parte em maiuscula: o "e" minusculo e a conjuncao, "E" pode ser Parte.
const ID = String.raw`[A-Z0-9][A-Z0-9]{0,2}[a-z]?(?:-[A-Za-z0-9]+)*(?![\w-]|\.\d)`;
const ID_LETRA = `(?=[A-Z])${ID}`;
const lista = (id: string) => String.raw`${id}(?:(?:\s*,\s*(?:and\s+)?|\s+e\s+|\s+and\s+)${id})*`;
const PARTE = String.raw`(?:[Pp]artes?|[Pp]arts?|PARTE|PART)\s+`;
const FASE = String.raw`(?:[Ff]ases?|[Pp]hases?|FASE|PHASE)\s+`;
const RE_IDS = [
  String.raw`\b${PARTE}(${lista(ID)})`,
  String.raw`(?<![\w.#-])(${lista(ID_LETRA)})\s+(?:[Mm]ergead[ao]s?|[Ff]echad[ao]s?|[Mm]erged|[Cc]losed)\b`,
  String.raw`^(${lista(ID_LETRA)})\.?$`,
];
// Parte com a fase dita: "Fase 204 E", "177 Parte D1", "Parte B da 197", "Part B of phase 197".
const RE_COM_FASE = [
  String.raw`(?<![\w.#/-])(?:${FASE})?(\d+)(?:\s*[:,(]?\s*${PARTE}${lista(ID)}|:?\s+${lista(ID_LETRA)})`,
  String.raw`(?:\b${PARTE}${lista(ID)}|(?<![\w.#-])${lista(ID_LETRA)})\s+(?:(?:da|of)\s+(?:${FASE})?|\(?${FASE})(\d+)`,
].join('|');
// Mencao que nao e espera: entre parenteses, ou "em paralelo com", "antes da", "independe da" ate o fim da frase.
const RE_NAO_ESPERA = /\([^()]*\)|\b(?:paralel|parallel|junto com|independ|antes d|before\s|n[ãa]o depende|not depend)[^;,.]*/gi;

const RE_SO_FEITAS = new RegExp(String.raw`^(?:${PARTE})?${lista(ID)}(?:\s+(?:[Mm]ergead[ao]s?|[Ff]echad[ao]s?|[Mm]erged|[Cc]losed))?\.?$`);

/** Le o pre-requisito contra as Partes da fase. So bloqueia outra Parte que existe na fase e segue aberta. */
export function lerPrerequisito(
  texto: string | null | undefined,
  partes: Pick<Parte, 'id' | 'status'>[],
  propria?: string,
  fase?: string,
): { bloqueio?: string; nota?: string } {
  const limpo = (texto ?? '').replace(/[*`]/g, '').trim();
  if (/^(?:nenhuma?\b|none\b|[-—–]?$)/i.test(limpo)) return {};
  const destaFase = limpo.replace(new RegExp(RE_COM_FASE, 'g'), (trecho, n1?: string, n2?: string) =>
    Number(n1 ?? n2) === Number(fase) ? trecho : ' ',
  );
  const espera = destaFase.replace(RE_NAO_ESPERA, ' ');
  const citados = new Set(
    RE_IDS.flatMap((re) => [...espera.matchAll(new RegExp(re, 'g'))].flatMap((m) => m[1].match(new RegExp(ID, 'g')) ?? [])),
  );
  if (propria) citados.delete(propria);
  const achadas = partes.filter((p) => citados.has(p.id));
  const abertas = achadas.filter(parteAberta).map((p) => p.id);
  if (abertas.length === 1) return { bloqueio: `espera a Parte ${abertas[0]}` };
  if (abertas.length) return { bloqueio: `espera as Partes ${abertas.slice(0, -1).join(', ')} e ${abertas[abertas.length - 1]}` };
  const tudoLido = citados.size > 0 && achadas.length === citados.size && destaFase === limpo;
  if (!tudoLido) return { nota: `Pré-requisito: ${tituloEmPortugues(texto ?? '')}` };
  // alem de "ids + mergeadas/fechadas" ha mais coisa (antes, depois, A+B, parenteses): mostra a celula junto
  return { nota: RE_SO_FEITAS.test(limpo) ? 'confira se a PR entrou' : `confira se a PR entrou · Pré-requisito: ${tituloEmPortugues(texto ?? '')}` };
}

// ---------------------------------------------------------------- execucoes
export function formatarDuracao(ms: number): string {
  const s = Math.max(0, Math.floor(ms / 1000));
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m} min ${String(s % 60).padStart(2, '0')} s`;
  const h = Math.floor(m / 60);
  return `${h} h ${String(m % 60).padStart(2, '0')} min`;
}

export function emAndamento(e: Pick<Execucao, 'estado'>): boolean {
  return e.estado === 'rodando' || e.estado === 'precisa_de_voce';
}

export function paraMs(iso: string | undefined): number | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  return Number.isNaN(t) ? null : t;
}

/** Tempo desde o inicio ate `fimMs` (agora, ou o ultimo sinal de vida quando ja acabou). */
export function tempoDecorrido(iniciadaEm: string, fimMs: number): string {
  const ini = paraMs(iniciadaEm);
  return ini === null ? '—' : formatarDuracao(fimMs - ini);
}

export function ultimoSinal(eventos: EventoExecucao[]): number | null {
  for (let i = eventos.length - 1; i >= 0; i--) {
    const t = paraMs(eventos[i].ts);
    if (t !== null) return t;
  }
  return null;
}

export function horaDoEvento(ts: string): string {
  const t = paraMs(ts);
  return t === null ? '' : new Date(t).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

/** Perto do fim da rolagem = acompanha; quem subiu fica onde esta. */
export function estaNoFim(scrollHeight: number, scrollTop: number, clientHeight: number, folga = 48): boolean {
  return scrollHeight - scrollTop - clientHeight <= folga;
}

// ---------------------------------------------------------------- Inicio
export interface ItemPrecisa {
  chave: string;
  origem: 'estado' | 'execucao';
  titulo: string;
  texto: string;
  para?: string; // rota interna
}

/** A caixa da conversa aceita mesmo uma resposta (permissao presa no terminal nao conta: escrever cancela). */
export const respondeNaTela = (e: Execucao): boolean =>
  grupoDe(e) === GRUPO_CHAT && !!(e.pode_responder || (e.pode_interromper && !e.espera_terminal));

export function juntarPrecisa(pendencias: Pendencia[], execucoes: Execucao[]): ItemPrecisa[] {
  // a execucao de "Rodar Parte" e o marcador do plano da mesma Parte sao uma decisao so
  const juntadas = new Set<Pendencia>();
  const deExec: ItemPrecisa[] = execucoes
    .filter((e) => e.estado === 'precisa_de_voce')
    .map((e) => {
      const doPlano = pendencias.filter((p) => !juntadas.has(p) && !!e.parte && e.parte === p.parte && Number(e.fase) === Number(p.fase));
      doPlano.forEach((p) => juntadas.add(p));
      const onde = respondeNaTela(e) ? '' : ' no terminal';
      return {
        chave: `exec-${e.id}`,
        origem: 'execucao',
        titulo: doPlano.length
          ? `Fase ${e.fase} · Parte ${e.parte} · espera por você`
          : (grupoDe(e) === GRUPO_CHAT && comecoDoPedido(e.params?.pedido)) || e.titulo,
        texto: doPlano.length
          ? `${doPlano.map((p) => p.texto).join(' ')}${onde && ' Responda no terminal.'}`
          : `A sessão do Claude está esperando uma resposta sua${onde}.`,
        para: `/execucoes/${e.id}`,
      };
    });
  const deEstado: ItemPrecisa[] = pendencias
    .filter((p) => !juntadas.has(p))
    .map((p, i) => ({
      chave: `est-${p.fase}-${p.parte ?? ''}-${i}`,
      origem: 'estado',
      titulo: `Fase ${p.fase}${p.parte ? ` · Parte ${p.parte}` : ''} · ${p.tipo === 'pergunta' ? 'pergunta aberta' : 'espera por você'}`,
      texto: p.texto,
      para: p.parte ? `/fases#${ancoraDaParte(p.fase, p.parte)}` : '/fases',
    }));
  return [...deExec, ...deEstado];
}

export const ancoraDaParte = (fase: string, parte: string): string => `parte-${fase}-${parte}`;

// ---------------------------------------------------------------- iniciar execucao
export interface PedidoInicio {
  acao: string;
  params: Record<string, string>;
}

export const ACAO_RODAR_PARTE = 'dev.rodar-parte';

export function pedidoRodarParte(fase: string, parte: string): PedidoInicio {
  return { acao: ACAO_RODAR_PARTE, params: { fase, parte } };
}

/** POST /api/execucoes (o token e o 403 velho sao tratados em api/cliente). */
export function iniciar(pedido: PedidoInicio): Promise<Execucao> {
  return apiPost<{ execucao: Execucao }>('/api/execucoes', pedido).then((r) => r.execucao);
}

export type ResultadoErro = { tipo: 'conflito'; texto: string; execucaoId: string } | { tipo: 'erro'; texto: string };

export function traduzirErroInicio(e: unknown): ResultadoErro {
  if (e instanceof ErroApi) {
    if (e.status === 409 && e.execucaoId) return { tipo: 'conflito', texto: e.message, execucaoId: e.execucaoId };
    return { tipo: 'erro', texto: e.message };
  }
  return { tipo: 'erro', texto: 'Algo deu errado. Tente de novo.' };
}

// ---------------------------------------------------------------- execucao de modulo
/** Modulo dono da execucao (acao de modulo/plugin: o grupo da acao e o id do modulo), ou undefined. */
export function moduloDaExecucao(e: Pick<Execucao, 'grupo' | 'area'>, modulos: ResumoModulo[] | undefined): ResumoModulo | undefined {
  const grupo = e.grupo ?? e.area;
  return grupo ? (modulos ?? []).find((m) => m.id === grupo) : undefined;
}

/** O estado de uma execucao de modulo em palavras simples, sem comando de terminal. */
export function estadoEmPalavras(estado: string | undefined, modulo: string): string {
  switch (estado) {
    case 'rodando':
      return `O Claude está fazendo isto agora. Pode voltar para ${modulo}: o resultado aparece lá quando ficar pronto.`;
    case 'precisa_de_voce':
      return `O Claude parou de trabalhar. Veja o resultado em ${modulo}.`;
    case 'terminou':
      return `Terminou. Veja o resultado em ${modulo}.`;
    case 'parada':
      return `Esta execução foi parada. O que ficou pronto continua em ${modulo}.`;
    case 'sumiu':
      return `Não acho mais esta sessão. Veja em ${modulo} o que ficou pronto.`;
    default:
      return `Ainda não sei o estado desta execução. Veja em ${modulo}.`;
  }
}
