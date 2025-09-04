# translation.py
import json
import os

class Translator:
    def __init__(self, language='en_US'):
        """
        Inicializa o tradutor para o idioma especificado.
        :param language: código do locale (e.g. 'pt_BR', 'en_US')
        """
        self.language = language
        self.translations = self._load_translations()

    def _load_translations(self):
        """
        Carrega o arquivo de tradução JSON com base no idioma selecionado,
        usando fallback para inglês se não encontrar o locale desejado.
        """
        # Caminho para a pasta 'locales' que contém os arquivos JSON
        locales_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'locales')
        # Tenta carregar o locale desejado
        path = os.path.join(locales_dir, f"{self.language}.json")
        if not os.path.exists(path):
            # Fallback para English (en_US.json) se o locale não existir
            path = os.path.join(locales_dir, 'en_US.json')
            if not os.path.exists(path):
                # Se nem o en_US existir, retorna dicionário vazio
                return {}

        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            # Em caso de erro de leitura/parse, evita quebra retornando vazio
            return {}

    def translate(self, key, **kwargs):
        """
        Obtém a tradução para uma chave específica.
        Se o valor for uma lista, retorna direto (útil para cabeçalhos de tabela).
        Caso contrário, formata a string com quaisquer kwargs.
        :param key: chave da tradução
        :param kwargs: parâmetros para formatação de string
        """
        text = self.translations.get(key, key)  # retorna key se não existir tradução
        # se for lista (ex: cabeçalhos de tabela), retorna sem formatar
        if isinstance(text, list):
            return text
        try:
            return text.format(**kwargs)
        except (KeyError, TypeError):
            # se falhar na formatação, devolve o texto bruto
            return text
