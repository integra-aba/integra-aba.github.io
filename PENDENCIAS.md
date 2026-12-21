# Integra ABA: pendências

Ideias combinadas para fazer depois. Quando uma for feita, ela sai desta lista.

## Gráficos automáticos a partir dos dados dos pacientes
Gerar os gráficos sozinhos, sem precisar montar do zero.
- **Decidir antes:** onde a Kauane registra os números dos programas.
  - Opção 1: na supervisão, com uma tabela rápida em "Programas evoluídos" (programa, % de acertos, status).
  - Opção 2: num registro de sessão separado.
  - Opção 3: nos dois.
- **Tipos de dado possíveis:**
  - % de acertos por programa (linha de evolução);
  - frequência de comportamentos-alvo;
  - status dos programas (em aquisição, critério atingido, manutenção);
  - atendimentos por mês (sai direto da agenda).
- **Ideia de uso:**
  - aba "Gráficos" na pasta do paciente;
  - botão "Inserir gráficos do paciente" no relatório de Evolução;
  - os mesmos gráficos disponíveis nos slides.

## Foto do paciente
- Foto opcional na ficha, tirada pela câmera ou escolhida da galeria. O app reduz o tamanho e guarda só no tablet.
- Aparece no lugar das iniciais: na lista, na pasta, na busca e na agenda.
- Caixa "Responsável autorizou o uso da foto" (autorização de uso de imagem).
- **Decidir:** se a foto sai também no cabeçalho dos relatórios impressos.

## Agenda (aguardando conversa com a Kauane sobre o formato)
- Visão semanal e diária com grade de horários.
- Status do atendimento (realizado, falta, desmarcado, reposição) e frequência do mês por paciente.
- Alterar só um dia de um compromisso repetido.
- Aviso de conflito de horário.
- Botão "Remarcar".
- Filtros por tipo e por paciente.
- Feriados nacionais.
- Exportar a frequência do mês (PDF ou planilha).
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
- Falta: o Matheus criar o projeto, rodar o `schema.sql` e passar a Project URL e a chave anon.

## Outras ideias oferecidas
- Seleção rápida também em "Estratégias e procedimentos" (Evolução): reforçamento, DTT, NET, modelagem…
- Campo de paciente também no tipo "Supervisão" da agenda.
- Conferir com a Kauane a lista de protocolos e de instrumentos.
