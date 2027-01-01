# Integra ABA: pendências

## Fila do agente de evolução (de cima para baixo)
O agente pega o primeiro item aberto, faz inteiro, testa, publica e marca FEITO (versão, data). Pode incluir itens novos no fim.

1. Lembrete de cópia de segurança: FEITO (v93, 22/12/2026)
2. Aviso de novidades: FEITO (v93, 22/12/2026)
3. Aceite dos termos: FEITO (v93, 22/12/2026)
   - Decidido em 22/12/2026: o app é experimental. Não precisa de empresa ou nome de responsável nos termos, nem de revisão de advogado. Não levantar de novo.
4. Formulário de sugestões dentro do app: FEITO (v94, 23/12/2026)
5. Feriados nacionais na agenda; botão "Remarcar"; alterar só um dia de um compromisso repetido: FEITO (v95, 25/12/2026)
6. Feriados do estado e da cidade: cadastrar os próprios em Ajustes (só data e nome): FEITO (v96, 28/12/2026)
7. Agenda: filtros por tipo e por paciente: FEITO (v97, 30/12/2026)
8. Exportar a frequência do mês em planilha: FEITO (v98, 01/01/2027)

Precisa do dono do app antes de começar: criptografar os dados guardados no aparelho, verificação em duas etapas, plano pago do Supabase, verificação do Google.

Ideias combinadas para fazer depois. Quando uma for feita, ela sai desta lista.

## Gráficos automáticos — FEITO (Bloco 3)
- Avaliação: pontuação por domínio do protocolo → gráfico de avaliação e reavaliações.
- Programas criados a partir da avaliação (ponto de partida) ou um por um; % de acerto registrada na sessão ou na supervisão → um gráfico por programa.
- Presença por atendimento na agenda → frequência mensal. Tudo na aba "Gráficos" da pasta e no "Inserir gráfico" do relatório.
- Inspirado no módulo TEA/ABA do Cliniconect: VB-MAPP e CARS aplicados item a item (mapa de marcos, % por domínio, onde parou), protocolos próprios da clínica, programas com alvos (linha de base, em treino, adquirido, manutenção), Aplicar sessão tentativa a tentativa com aviso de critério atingido, alvos adquiridos acumulados e PTI gerado dos programas.
- A validar com a Kauane: estrutura item a item do ABLLS-R, AFLS, Portage, Socially Savvy e Social Skills (hoje por domínio, ou ela cadastra como protocolo da clínica); gráficos do paciente também nos slides.

## Foto do paciente
- Foto opcional na ficha, tirada pela câmera ou escolhida da galeria. O app reduz o tamanho e guarda só no tablet.
- Aparece no lugar das iniciais: na lista, na pasta, na busca e na agenda.
- Caixa "Responsável autorizou o uso da foto" (autorização de uso de imagem).
- **Decidir:** se a foto sai também no cabeçalho dos relatórios impressos.

## Agenda (aguardando conversa com a Kauane sobre o formato)
- Visão semanal e diária com grade de horários.
- Status do atendimento (realizado, falta, desmarcado, reposição) e frequência do mês por paciente.
- Alterar só um dia de um compromisso repetido: FEITO (v95).
- Aviso de conflito de horário: FEITO.
- Botão "Remarcar": FEITO (v95).
- Filtros por tipo e por paciente: FEITO (v97).
- Feriados nacionais: FEITO (v95).
- Exportar a frequência do mês: FEITO em PDF e em planilha (v98).
- Perguntas para ela:
  - vê melhor por semana ou por dia;
  - horário de trabalho;
  - quais status a clínica usa;
  - para quem serve a frequência (supervisão, convênio, família);
  - se ela atende ou coordena a agenda da equipe.

## Acesso em vários aparelhos (Supabase): depois dos blocos
Decidido: só a Kauane no teste, em tablet, celular, computador da clínica e computador de casa. Depois, abrir para outros usuários, cada um com conta e dados próprios.
- Banco: Supabase, região São Paulo. Estrutura pronta em `supabase/schema.sql`.
- Login por e-mail e senha, mais o PIN para o desbloqueio rápido.
- Dados criptografados no aparelho antes de subir. Cada conta só vê os próprios dados (Row Level Security).
- Funciona sem internet e sincroniza quando a conexão volta. Os dados atuais do tablet sobem no primeiro login.
- Vídeos como link, por causa do limite de 1 GB de arquivos no plano gratuito.
- Antes de abrir para outros usuários: termos de uso e política de privacidade (LGPD) e plano pago, para o projeto não pausar.
- FEITO: projeto criado, login, sincronização criptografada, recuperação de senha e de PIN, painel de acompanhamento (dashboard no Claude).
- Falta: robô do Gmail dos lembretes das ATs; proteção contra senhas vazadas (Supabase).

## Outras ideias oferecidas
- Seleção rápida em "Estratégias e procedimentos" (Evolução): FEITO.
- Gráficos do paciente nos slides (botão "Gráfico de paciente" no slide Imagem + tópicos): FEITO.
- Campo de paciente no tipo "Supervisão" da agenda: FEITO.
- Conferir com a Kauane a lista de protocolos e de instrumentos.

## Bloco 4 — FEITO
- Menu em grupos (dia a dia, Clínica, Meu espaço) com Ajustes no fim; Gráficos livres foram para dentro de Relatórios (e do "Inserir gráfico").
- Busca geral (botão Buscar, tecla / ou Ctrl+K) em pacientes, relatórios, supervisões, programas, caderno, estudos, slides, tarefas e agenda.
- Supervisão marcada na agenda com paciente → "Registrar supervisão" abre o registro já preenchido; o setor de Supervisão lista as marcadas sem registro (últimos 14 dias).
- Foto do paciente: FEITO (no cadastro ou tocando na foto da pasta).
- Biblioteca completa do VB-MAPP (níveis 1, 2 e 3 — 170 programas) com os textos da Kauane: FEITO.
