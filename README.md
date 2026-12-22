# Skills Bundle · Codex e Claude Code no Windows + WSL2

Este é o setup que uso para programar no **VS Code conectado ao WSL2** e, de vez em quando, no **Codex App do Windows**. Também tenho um perfil opcional para **Claude Code no WSL2**, com memória independente. As skills ficam disponíveis para o usuário em todos os projetos. No dia a dia, peço o trabalho pelo chat.

[Baixar o ZIP](https://github.com/guilhermehpmoraes/skills-bundle/archive/refs/heads/main.zip) · [Instalar](#instalação) · [Ver as 24 skills](#as-24-skills) · [Verificar e atualizar](#verificação-e-atualização)

| Ambiente | Skills do bundle | Memória | Navegador |
|---|---:|---|---|
| Codex no VS Code/WSL2 | **24** | AI Memory por projeto | Edge do Windows via WSL |
| Claude Code no VS Code/WSL2 | **24** | AI Memory em banco separado | Edge do Windows via WSL |
| Windows nativo | **21** | Memória nativa do Codex | Edge do Windows |

> [!IMPORTANT]
> **Quem instalar recebe meu perfil pessoal completo.** No WSL, as regras de Git Flow orientam o Codex a abrir branches de trabalho em repositórios com Git Flow configurado. Após um `finish` bem-sucedido, autorizam o push da branch de desenvolvimento. Para release ou hotfix, autorizam também o push da branch de produção e da tag criada. As permissões da sessão continuam valendo. Leia [as regras](profiles/wsl/git-flow.md), [branch-manager](skills/branch-manager/SKILL.md) e [commit-message](skills/commit-message/SKILL.md) antes de instalar. O instalador em si não publica código nem inicializa Git Flow nos seus projetos.

## Instalação

### 1. Prepare o ambiente uma vez

- Use **Windows x64** com Edge, Git para Windows e o **Codex App** instalado. Abra o app, faça login e conclua a configuração do ambiente de execução. O instalador usa o Python e o Node fornecidos pelo app.
- Instale uma distribuição **WSL2 x86-64** com usuário comum, Bash, Git, `curl` e Python **3.11 ou superior**. Para usar o fluxo de branches, tenha o comando `git flow` instalado. Mantenha a interoperabilidade com o Windows ativa.
- No VS Code, instale a extensão **WSL**, abra uma pasta na distribuição e instale a extensão **Codex** nessa janela remota. Abra o Codex nela e faça login. Confira o indicador `WSL: nome-da-distro` na janela. Abrir só o terminal Linux em uma janela local não muda onde a extensão roda.
- Use o diretório padrão `~/.codex` nos dois sistemas. A instalação requer conexão para buscar os executáveis, as dependências e o plugin oficial. Não é preciso criar uma chave de API para o instalador.

### 2. Instale com dois cliques

1. [Baixe o ZIP da branch main](https://github.com/guilhermehpmoraes/skills-bundle/archive/refs/heads/main.zip) e extraia a pasta inteira em um diretório do Windows, por exemplo `C:\dev\skills-bundle`.
2. Confira se a distribuição padrão do WSL é a que você usa no VS Code. Em caso de dúvida, siga a opção de PowerShell abaixo.
3. Abra **`Instalar.cmd`** com dois cliques, como usuário normal. Espere a mensagem de sucesso dos dois ambientes.
4. Inicie uma conversa nova no VS Code e no app. Se a extensão já estava aberta e a lista ainda estiver antiga, recarregue a janela.

O instalador detecta os diretórios do usuário e a extensão remota. O perfil foi testado com Arch Linux no WSL2. Outras distribuições x86-64 com os mesmos pré-requisitos podem ser selecionadas pelo nome.

<details>
<summary><strong>Alternativa pelo PowerShell, inclusive para escolher a distribuição</strong></summary>

Abra o PowerShell **no Windows**. Se baixou o ZIP, entre na pasta extraída e pule os dois primeiros comandos.

```powershell
git clone https://github.com/guilhermehpmoraes/skills-bundle.git
Set-Location skills-bundle
wsl.exe --list --verbose
```

Use o nome que aparece na primeira coluna. Exemplo para Arch Linux

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Distro archlinux
```

Para Ubuntu, troque `archlinux` pelo nome listado, por exemplo `Ubuntu-24.04`. Sem `-Distro`, o WSL escolhe a distribuição padrão. A opção de execução do PowerShell vale apenas para o processo do instalador.

</details>

### 3. Confira o resultado

O instalador consulta o próprio Codex para conferir as skills carregadas e a configuração de memória. Procure **21** no Windows e **24** no WSL. Outras skills do seu usuário podem aparecer junto.

Uma forma de testar pelo chat, em um repositório de exemplo, é pedir

> Investigue separadamente um problema de paginação na API e uma inconsistência visual da tela. Use os subagentes do Superpowers quando fizer sentido. Não edite arquivos. Mostre os achados e diga quais modelos conseguiu selecionar.

Para tarefas comuns, fale normalmente. Por exemplo, “Corrige o cálculo do total e cria um teste de regressão” ou “Melhora a leitura desse formulário no celular e testa o envio”.

## Claude Code no WSL2 (opcional)

O perfil usa as mesmas 24 skills do WSL2, sem alterar as skills instaladas no Codex. O Superpowers é instalado separadamente pelo [marketplace oficial do projeto](https://github.com/obra/superpowers-marketplace), para usar as ferramentas e modelos do próprio Claude.

1. Instale primeiro o bundle do Codex no Windows, de modo que o Node e o Playwright do Windows estejam disponíveis.
2. Abra a extensão Claude Code na janela remota do VS Code e conclua seu login. Respeite as políticas da conta de trabalho e as permissões de plugins da organização.
3. Execute **`Instalar-Claude.cmd`** com dois cliques. Esse instalador atua somente no perfil do Claude no WSL.
4. Abra uma nova conversa do Claude Code e use o chat normalmente.

Quem quiser instalar os dois perfis de uma vez, escolher a distribuição ou verificar uma instalação pode usar o PowerShell.

~~~powershell
# Windows e WSL: Codex + Claude Code
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Claude -Distro archlinux

# Só Claude, quando o bundle do Windows já estiver instalado
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -ClaudeOnly -Distro archlinux

# Simulação ou verificação dos dois perfis
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Claude -Distro archlinux -Simulate
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Claude -Distro archlinux -Check
~~~

As nove skills adaptadas são instaladas em `~/.claude/skills`. O instalador integra as mesmas regras de desenvolvimento ao `~/.claude/CLAUDE.md`, substituindo a seção Git Flow com esse título, e preserva as outras configurações em `~/.claude/settings.json`. As versões anteriores dos arquivos e skills substituídos ficam em `~/.claude/backups/skills-bundle-<data-hora>`. As skills e plugins corporativos existentes continuam disponíveis conforme as permissões da organização.

**Memória separada.** O Claude usa `~/.local/share/claude-ai-memory` e o Codex usa `~/.local/share/codex-ai-memory`. Os bancos são independentes, inclusive quando os agentes trabalham no mesmo repositório. O perfil do Claude desativa a memória automática nativa para usar o AI Memory local e nunca importa as conversas ou notas do Codex. A leitura dessas notas durante conversas segue a política de dados da organização.

### Migrar uma memória nativa existente

Se você já usava a memória nativa no WSL, o bundle inclui uma migração de Markdown para não começar com o AI Memory vazio. Ela é opcional e explícita: peça pelo chat para migrar a memória do Codex ou do Claude para o projeto atual. A skill mostra primeiro uma prévia e, com esse pedido de migração, grava no banco do agente ativo. Os arquivos nativos ficam intactos. O instalador não importa dados automaticamente.

- **Codex no WSL:** as origens padrão ficam em `${CODEX_HOME:-$HOME/.codex}/memories` e `${CODEX_HOME:-$HOME/.codex}/memories_v2`. A memória do Codex pode misturar projetos; selecione só as notas do repositório atual. A skill não importa JSONL nem histórico bruto de conversa.
- **Claude Code no WSL:** use a pasta `memory` daquele repositório em `~/.claude/projects/<project>/memory`, ou o destino personalizado de `autoMemoryDirectory`. O `MEMORY.md` e os arquivos de tópicos vão para o banco do Claude.
- **Windows nativo:** o Codex continua com sua memória nativa, conforme o perfil deste bundle. Essa migração cobre os perfis WSL onde o bundle usa AI Memory.

Exemplos de pedidos pelo chat:

> Migra para o AI Memory do Codex as notas nativas deste repositório no WSL. Mostra a prévia, importa só o que pertence a este projeto e mantém a origem.

> Migra o auto memory nativo do Claude deste projeto para o AI Memory do Claude, sem misturar com o Codex.

Se preferir executar o auxiliar diretamente, rode a partir da raiz do repositório de destino. `--source` pode ser repetido no Codex para passar as pastas existentes; `--include` filtra por caminho relativo quando a origem reúne vários projetos. Sem `--apply`, nada é gravado.

~~~bash
# Claude Code: use a pasta memory do projeto atual
python3 -B "$HOME/.claude/skills/ai-memory/scripts/migrate_native_memory.py" \
  --source "$HOME/.claude/projects/<project>/memory"

# Depois de conferir a prévia, repita com --apply para importar
python3 -B "$HOME/.claude/skills/ai-memory/scripts/migrate_native_memory.py" \
  --source "$HOME/.claude/projects/<project>/memory" --apply
~~~

Cada nota importada recebe um destino estável em `notes/`. Repetir a migração não grava de novo as notas idênticas; se uma página de destino mudou, o script para e pede revisão em vez de sobrescrever. Uma pasta personalizada do Claude deve ser passada como `--source` depois de confirmar que pertence ao projeto atual.

## As 24 skills

### Superpowers · 15 nos dois ambientes

O [Superpowers](https://github.com/obra/superpowers) é o único orquestrador. Os módulos originais decidem como dividir o trabalho e orientam a escolha dos modelos disponíveis. Não há uma tabela fixa de modelos. Projetos, permissões e planos de conta podem limitar a delegação. Mais agentes também podem aumentar o consumo.

| Função | Skills |
|---|---|
| Seleção e diagnóstico do fluxo | [using-superpowers](vendor/superpowers/skills/using-superpowers/SKILL.md), [diagnosing-superpowers](vendor/superpowers/skills/diagnosing-superpowers/SKILL.md) |
| Desenho e implementação de funcionalidades | [brainstorming](vendor/superpowers/skills/brainstorming/SKILL.md), [writing-plans](vendor/superpowers/skills/writing-plans/SKILL.md), [executing-plans](vendor/superpowers/skills/executing-plans/SKILL.md) |
| Divisão de trabalho e seleção de modelos | [subagent-driven-development](vendor/superpowers/skills/subagent-driven-development/SKILL.md), [dispatching-parallel-agents](vendor/superpowers/skills/dispatching-parallel-agents/SKILL.md) |
| Bugs, testes e verificação final | [systematic-debugging](vendor/superpowers/skills/systematic-debugging/SKILL.md), [test-driven-development](vendor/superpowers/skills/test-driven-development/SKILL.md), [verification-before-completion](vendor/superpowers/skills/verification-before-completion/SKILL.md) |
| Revisão de código | [requesting-code-review](vendor/superpowers/skills/requesting-code-review/SKILL.md), [receiving-code-review](vendor/superpowers/skills/receiving-code-review/SKILL.md) |
| Worktrees e conclusão de branches | [using-git-worktrees](vendor/superpowers/skills/using-git-worktrees/SKILL.md), [finishing-a-development-branch](vendor/superpowers/skills/finishing-a-development-branch/SKILL.md) |
| Criação de skills | [writing-skills](vendor/superpowers/skills/writing-skills/SKILL.md) |

### Economia e frontend · 6 nos dois ambientes

| Skill | Uso |
|---|---|
| [Caveman](skills/caveman/SKILL.md) | Respostas técnicas diretas, mantendo as explicações quando solicitadas. |
| [Ponytail](skills/ponytail/SKILL.md) | Código simples, reaproveitamento de componentes e menos abstrações desnecessárias. |
| [RTK OSS](skills/rtk/SKILL.md) | Redução de saídas extensas de comandos compatíveis. Sem interceptar todo o terminal. |
| [UI/UX Pro Max](skills/ui-ux-pro-max/SKILL.md) | Pesquisa de referências de cores, tipografia, layout e padrões de interface. |
| [Impeccable](skills/impeccable/SKILL.md) | Refinamento visual, acessibilidade e crítica de UX. |
| [Playwright CLI](skills/playwright-cli/SKILL.md) | Teste de fluxos, interação, responsividade e capturas em um navegador isolado. |

### Memória e Git · 3 exclusivas do WSL

| Skill | Uso |
|---|---|
| [AI Memory](skills/ai-memory/SKILL.md) | Notas de decisões e continuidade por raiz do repositório, armazenadas localmente. |
| [Branch Manager](skills/branch-manager/SKILL.md) | Git Flow com as branches de produção e desenvolvimento configuradas no projeto. |
| [Commit Message](skills/commit-message/SKILL.md) | Commits agrupados por objetivo, em inglês, com gitmoji e Conventional Commits. |

## O que muda no computador

- As skills locais vão para `~/.agents/skills` de cada ambiente. As duas de Git ficam em `~/.codex/skills` no Linux. O Superpowers vem do catálogo oficial do Codex. A cópia em `vendor/` serve para consulta da versão 7.1.0. Não copie essa pasta para as skills globais. O catálogo pode entregar uma versão mais nova.
- O instalador mescla as instruções em `~/.codex/AGENTS.md` e ajusta as opções de memória de `~/.codex/config.toml`. Preserva o modelo principal, opções alheias e instruções fora do bloco gerenciado. [Perfil Windows](profiles/windows/instructions.md) · [Perfil WSL](profiles/wsl/instructions.md).
- A memória nativa fica ativa no Windows. No WSL, a geração e a consulta de memória nativa ficam desligadas. O AI Memory registra notas em `~/.local/share/codex-ai-memory` quando o agente usa a skill e tem permissão. Não importa sessões antigas nem abre uma porta de rede. Mudar a pasta ou worktree pode mudar a coleção.
- O Playwright no WSL usa o Node e o Edge do Windows. A aplicação Linux deve estar acessível pelo Windows via `localhost`. Use dados fictícios para testes.
- Os downloads do [manifesto](artifacts.json) são conferidos por SHA-256. O repositório não contém credenciais, histórico, notas pessoais, binários pré-compilados ou a pasta `node_modules`. Veja as [origens, versões e licenças](SOURCES.md).

## Verificação e atualização

No PowerShell, dentro da pasta extraída ou clonada, use qualquer uma das opções abaixo. Acrescente `-Distro nome` quando necessário.

```powershell
# Ensaia duas instalações locais em pastas temporárias, sem instalar o plugin
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Simulate

# Confere a instalação existente sem reescrever o perfil
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Check
```

Para atualizar, baixe a nova versão ou execute `git pull --ff-only` no clone e repita a instalação. Se usa também o Claude, acrescente `-Claude` ao atualizar e verificar os dois perfis. Pastas das skills de mesmo nome podem ser substituídas por inteiro. Para guardar personalizações, edite seu próprio fork.

**Backup e reversão.** Em cada sistema, o instalador move os destinos locais substituídos para `~/.codex/backups/skills-bundle-<data-hora>/`, mantendo os caminhos relativos à pasta do usuário. Confira o caminho exibido. Para desfazer, compare as versões, recupere os arquivos anteriores e remova somente as skills acrescentadas pelo bundle. Se os arquivos globais forem novos, retire o bloco entre os marcadores `codex-dev-bundle`, as regras de Git Flow adicionadas e os ajustes de memória. O plugin é gerenciado separadamente em Plugins do Codex. As notas do AI Memory ficam fora do backup. Não publique backups de perfil.

| Problema | O que conferir |
|---|---|
| Distribuição errada ou Python ausente | Use `wsl.exe --list --verbose`, selecione a distribuição correta e instale Python 3.11+ e curl nela. |
| Motor do Codex não encontrado | Abra a extensão dentro da janela remota do VS Code, conclua o login e confirme que o app nativo já terminou de configurar o runtime. |
| Skills ausentes ou duplicadas | Aguarde a sincronização do catálogo, confira o plugin Superpowers, remova cópias manuais duplicadas e repita a verificação. |
| Uma etapa falhou depois de instalar a outra | Corrija a causa e execute novamente. Windows, WSL e catálogo não são uma única transação. |
| SHA-256 incorreto | Pare e confira a origem e a versão do arquivo. Não desative a validação. |
