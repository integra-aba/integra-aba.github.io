# Varredura automática do Integra ABA

Abre todas as telas e as janelas principais nos 10 temas e em 3 tamanhos de tela
(computador, tablet, celular) e procura erros de programação, texto ilegível e
conteúdo vazando da tela.

    python3 -m http.server 8765   # na raiz do repositório
    python3 tests/sweep.py        # resultado em /tmp/sweep/result.json

Avisos de contraste nos botões do tema Purple são falso positivo (o fundo é um degradê).
