# Integra ABA: como colocar no tablet

O app é um site estático: `index.html`, `sw.js`, `manifest.webmanifest`, ícones e a pasta `lib/` (leitor de PDF).
Os dados (agenda, notas, PDFs, relatórios) ficam **só no navegador do tablet** (IndexedDB). Nada vai para o servidor.

## 1. Publicar (uma vez, uns 5 minutos): GitHub Pages
1. Crie um repositório no GitHub (ex.: `integra-aba`). Pode ser público: só o código fica lá, os dados não.
2. Envie **todo o conteúdo desta pasta** para a raiz do repositório (Add file → Upload files).
3. Settings → Pages → Source: *Deploy from a branch* → Branch `main` / `(root)` → Save.
4. Em 1–2 minutos o endereço fica no ar: `https://integra-aba.github.io/` (repositório integra-aba/integra-aba.github.io)

> Precisa ser HTTPS (GitHub Pages já é). Abrir o `index.html` direto do armazenamento do tablet não funciona bem no Android: o navegador bloqueia o salvamento dos dados e os avisos.

## 2. Instalar no Xiaomi Pad SE
1. Abra o endereço no **Chrome**.
2. Menu ⋮ → **Adicionar à tela inicial** → **Instalar**.
3. Abra pelo ícone "Integra ABA". Ele roda em tela cheia e funciona sem internet.
4. Na tela Início, toque em **Ativar avisos**.
5. O nome da Kauane já vem preenchido. Em Ajustes, coloque o nome da clínica (sai nos relatórios).

## 3. Lembretes
- **No tablet:** aparecem com som e notificação enquanto o app estiver aberto ou em segundo plano.
- **Por e-mail:** em cada compromisso, toque em **📅 Salvar no Google Agenda** e salve lá. Configure uma única vez em
  calendar.google.com → ⚙️ Configurações → (agenda dela) → **Notificações de eventos** → Adicionar → **E-mail**, 30 min.
  Depois disso, o Google manda o e-mail, mesmo com o tablet desligado.
- Atendimentos que se repetem (ex.: toda semana) vão para o Google Agenda já como repetição.

## 4. Backup (importante)
Se alguém limpar os dados do Chrome, o conteúdo some. Em **Ajustes → Backup**, baixe a cópia e guarde no Google Drive.
O app lembra disso na tela Início a cada 7 dias.

## 5. Atualizar o app
Troque os arquivos no repositório. O tablet pega a versão nova na próxima vez que abrir com internet, e os dados continuam.
Se mudar o `sw.js`, aumente o número em `CACHE='integra-aba-v4'` para forçar a atualização.
