# Guia técnico para quem mexe no app

- App em um arquivo só (`index.html`, JavaScript sem framework), no GitHub Pages. `sw.js` busca a rede primeiro. Dados em IndexedDB; a nuvem (Supabase) recebe tudo já criptografado no aparelho.
- Trabalhe no ramo `noturno`. Publicar: `./bump.sh`, `python3 tests/make_staging.py`, commit, juntar no `main` (`--ff-only`) e enviar os dois ramos. Só `teste/`: `make_staging.py` sem `bump.sh`.
- Conferir no ar: `version.json` com o número novo.

## Testes (na raiz, com `python3 -m http.server 8765` rodando)
| Teste | O que cobre |
|---|---|
| `tests/tips_test.py [celular\|deitado\|tablet\|pc]` | tutorial de cada função (gere `teste/` antes; cerca de 2 min por tamanho) |
| `tests/android_test.py` | 7 aparelhos: cadastro, PIN, teclado, nuvem de mentira |
| `tests/avisos_test.py [celular\|tablet\|pc]` | cópia de segurança, novidades e aceite dos termos |
| `tests/sugestoes_test.py [celular\|tablet\|pc]` | formulário de sugestões e aba do administrador |
| `tests/sugestoes_test.sh` | regras do banco das sugestões, em Postgres local |
| `tests/agenda_test.py [celular\|tablet\|pc]` | feriados (nacionais e cadastrados), filtros, Remarcar e mudança de um dia da repetição |
| `tests/frequencia_test.py [celular\|tablet\|pc]` | frequência do mês em planilha: abre o arquivo e confere contas, datas e horários (precisa de `openpyxl`) |
| `tests/gcal_test.py` | Google Agenda de mentira |
| `tests/sweep.py [tema]` | telas em todos os temas e tamanhos |
| `tests/lembretes_test.sh` | regras do banco dos lembretes, em Postgres local |

Nunca use contas nem dados reais em teste.

## Padrões
- Textos para a usuária: português do Brasil, simples, sem travessão e sem termo técnico.
- Tela ou janela nova ganha um item em `TIPS` (tutorial da primeira vez) e o caminho em `tests/tips_test.py`.
- Mudança visível ganha uma entrada em `NEWS`, no topo da lista, com o número da versão que vai ao ar.
- Aviso que abre sozinho entra em `noticeTick` (um de cada vez, só com a pessoa livre). Avisos curtos não precisam de tutorial em `TIPS`.
- Mudou os termos de forma relevante: troque `TERMS_V` no app e a data em `termos.html`. O app pede novo aceite.
- Campo de configuração que vale só para o aparelho entra em `LOCAL_CFG`; o resto sincroniza com a conta.
- Mudar dia, horário ou repetição de um compromisso passa por `evPlan`, `evBad` e `evApply`, que preservam as presenças (`st`) e não repetem o endereço do Google (`gid`).
- Filtros da agenda: `AGF` (só na memória). A tela da agenda usa `agItems(dia)`; todo o resto usa `itemsOn(dia)`, que nunca filtra. Janela aberta pela agenda usa `agAfter` para o que foi salvo não sumir.
- Feriados: `holOf(dia)` calcula, sem lista por ano. Lei nova de feriado entra ali. Os da cidade e do estado são itens `feriado` (`title`, `date`, `ano`), cadastrados em Ajustes (`holModal`).
- Planilhas: `freqSheets` monta as linhas e `freqXlsx` baixa. Data, hora e porcentagem vão como número com formato, nunca como texto; anotações clínicas ficam de fora.
- Celular de 360 px sem nada cortado; campos com letra de 16 px ou mais.
- Mudou o uso de dados: atualize `privacidade.html` e avise no app antes.
