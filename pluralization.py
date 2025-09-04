# pluralization.py
import re

# Regras de singularização para cobrir casos comuns em inglês.
# (Padrão Plural, Substituição Singular)
RULES = [
    (r'(?i)(quiz)zes$', r'\1'),
    (r'(?i)(matr)ices$', r'\1ix'),
    (r'(?i)(vert|ind)ices$', r'\1ex'),
    (r'(?i)^(ox)en$', r'\1'),
    (r'(?i)(alias|status)es$', r'\1'),
    (r'(?i)(o)es$', r'\1'),
    (r'(?i)(cris|ax|test)es$', r'\1is'),
    (r'(?i)(shoe)s$', r'\1'),
    (r'(?i)([^aeiouy]|qu)ies$', r'\1y'),
    (r'(?i)(x|ch|ss|sh)es$', r'\1'),
    (r'(?i)(s|z)es$', r'\1'), # REGRA NOVA/AJUSTADA para topazes, etc.
    (r'(?i)(m|l)ice$', r'\1ouse'),
    (r'(?i)(bus)es$', r'\1'),
    (r'(?i)(cact)i$', r'\1us'),
    (r'(?i)(vir)i$', r'\1us'),
    (r'(?i)(leav|calv|halv|el)es$', r'\1e'),
    (r'(?i)(kniv|liv|wiv)es$', r'\1e'),
    (r'(?i)s$', '') # Regra geral para remover 's' no final
]

# Palavras que são exceções e não devem ser alteradas pela regra geral.
EXCEPTIONS = {
    'steel boots', 'ancient legs', 'golden armor', 'magic plate armor',
    'chaos mace', 'chaos shield', 'strange symbol', 'blue robe',
    'shadowfall', 'demonic essence', 'the stinger', 'shield of the heroes',
    'boots of haste' # Adicionado por segurança
}

def singularize(word):
    """Converte uma palavra em inglês do plural para o singular de forma inteligente."""
    lower_word = word.lower().strip()
    
    if lower_word in EXCEPTIONS:
        return lower_word

    for pattern, replacement in RULES:
        if re.search(pattern, lower_word):
            return re.sub(pattern, replacement, lower_word)
            
    return lower_word