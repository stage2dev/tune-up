"""Marcadores de 'preciso de você' e 'Parte fechada' no PROGRESS, em pt e en.

Funções puras usadas pelo leitor_md.py. Python 3.9, só biblioteca padrão.
"""
import re

# Valem em qualquer projeto, além dos `names` do perfil (templates/names.json).
MARCAS_PRECISO = ("PRECISO DE VOCÊ:", "NEED YOU:")
MARCAS_FECHADA = ("Parte {X} fechada", "Part {X} closed")

# Variação antiga do marcador com o nome da pessoa ("PRECISO DO <NOME>:"), vista em fases reais.
RE_PRECISO_DE_ALGUEM = re.compile(r"PRECISO D[OA] [A-ZÀ-Ý]{2,30}:")
# Marcador citado como regra do /goal ("OR you wrote PRECISO DE VOCÊ:") não é pedido real.
RE_ANTES_MARCADOR = re.compile(r"(?:wrote|escreveu|escreva|escrever|or|ou)\s*$", re.I)
# Antes do marcador 'Parte X fechada' só vale começo de linha/título, bullet, número de lista
# ou fim de oração ('data —', '.', ':', ';', '('). 'só com a', 'depois da', 'quando', 'até' ficam fora.
RE_PREFIXO_LISTA = re.compile(r"^\s*(?:[-*+]|\d+[.)])?\s*$")
RE_FIM_DE_ORACAO = re.compile(r"(?:[.:;—–(]|\s-)$")
RE_CONDICAO = re.compile(r"\b(?:com|da|de|do|a|quando|at[eé]|ap[oó]s|antes|sem|se|que)$", re.I)

RE_LINK = re.compile(r"\[([^\]]+)\]\([^)\s]*\)")
RE_INICIO_DE_LINHA = re.compile(r"^\s*(?:#{1,6}\s+|>\s*|[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+)+")
SEPARADORES = r"\s*(?:[:—–·-]\s*)?"


def abre_clausula(prefixo):
    p = re.sub(r"[\s*_#>~]+$", "", prefixo)
    if RE_PREFIXO_LISTA.match(p):
        return True
    if RE_CONDICAO.search(p):
        return False
    return bool(RE_FIM_DE_ORACAO.search(p))


def tem_marcador(limpa, marcadores):
    """`marcadores` em minúsculas."""
    baixo = limpa.lower()
    for mk in marcadores:
        i = baixo.find(mk)
        while i >= 0:
            if not RE_ANTES_MARCADOR.search(baixo[max(0, i - 16):i]):
                return True
            i = baixo.find(mk, i + 1)
    for m in RE_PRECISO_DE_ALGUEM.finditer(limpa):
        if not RE_ANTES_MARCADOR.search(baixo[max(0, m.start() - 16):m.start()]):
            return True
    return False


def _sem_markdown(linha):
    # pedaço ímpar = dentro de `código`: sai a crase, fica o conteúdo ('src/**' não é negrito)
    pedacos = re.split(r"`([^`]*)`", RE_INICIO_DE_LINHA.sub("", linha))
    return "".join(x if i % 2 else RE_LINK.sub(r"\1", x).replace("**", "") for i, x in enumerate(pedacos)).strip()


def limpar_pedido(linhas, pid, marcadores):
    """Texto do pedido para a tela: sem markdown e sem repetir o marcador e a Parte no começo."""
    texto = " · ".join(t for t in map(_sem_markdown, linhas) if t)
    prefixos = [re.escape(m) for m in marcadores] + ["(?-i:%s)" % RE_PRECISO_DE_ALGUEM.pattern]
    if pid:  # só a Parte que a tela já mostra ao lado; 'Parte B e C ...' fica
        prefixos.append(r"(?:Parte|Part)\s+%s(?=\s*[:—–·]|\s+-)" % re.escape(pid))
    inicio = re.compile(r"^(?:%s)%s" % ("|".join(prefixos), SEPARADORES), re.I)
    anterior = None
    while anterior != texto:
        anterior, texto = texto, inicio.sub("", texto).strip()
    return texto or " · ".join(linhas)
