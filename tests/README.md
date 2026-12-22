# Varredura automática do Integra ABA

Abre todas as telas e as janelas principais nos 10 temas e em 3 tamanhos de tela
(computador, tablet, celular) e procura erros de programação, texto ilegível e
conteúdo vazando da tela.

    python3 -m http.server 8765   # na raiz do repositório
    python3 tests/sweep.py        # resultado em /tmp/sweep/result.json

Avisos de contraste nos botões do tema Purple são falso positivo (o fundo é um degradê).

## Versão de teste (correções da varredura noturna)

Endereço: https://matheusclark.github.io/integra-aba/teste/

- Gerada por `python3 tests/make_staging.py [fonte]`.
- Não usa o Supabase, guarda os dados separados do app de verdade e já vem com dados de exemplo.
- Fluxo da varredura noturna: as correções são feitas no `index.html` do ramo `noturno`
  (que NÃO vai para os usuários). A partir dele é gerada `teste/index.html`, publicada no `main`.
  De manhã o Matheus confere o endereço de teste; quando ele aprovar, o ramo `noturno`
  é juntado ao `main`, roda `./bump.sh` e aí vai para todos.
