# Skills Bundle · Codex e Claude Code no Windows + WSL2

Este é o setup que uso para programar no **VS Code conectado ao WSL2** e, de vez em quando, no **Codex App do Windows**. O bundle também oferece perfis opcionais para **Claude Code no WSL2 e no Windows**. Cada ferramenta usa sua memória nativa. As skills ficam disponíveis para o usuário em todos os projetos. No dia a dia, peço o trabalho pelo chat.

[Baixar o ZIP](https://github.com/guilhermehpmoraes/skills-bundle/archive/refs/heads/main.zip) · [Instalar](#instalação) · [Ver as 23 skills](#as-23-skills) · [Verificar e atualizar](#verificação-e-atualização)

| Ambiente | Skills do bundle | Memória | Navegador |
|---|---:|---|---|
| Codex no VS Code/WSL2 | **23** | Memória nativa do Codex | Edge do Windows via WSL |
| Claude Code no VS Code/WSL2 | **23** | Auto memory nativa do Claude Code | Edge do Windows via WSL |
| Codex no Windows | **21** | Memória nativa do Codex | Edge do Windows |
| Claude Code no Windows (opcional) | **15** do Superpowers | Configuração existente | Configuração existente |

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

O instalador consulta o próprio Codex para conferir as skills carregadas e a configuração da memória nativa. Procure **21** no Windows e **23** no WSL. Outras skills do seu usuário podem aparecer junto.

Uma forma de testar pelo chat, em um repositório de exemplo, é pedir

> Investigue separadamente um problema de paginação na API e uma inconsistência visual da tela. Use os subagentes do Superpowers quando fizer sentido. Não edite arquivos. Mostre os achados e diga quais modelos conseguiu selecionar.

Para tarefas comuns, fale normalmente. Por exemplo, “Corrige o cálculo do total e cria um teste de regressão” ou “Melhora a leitura desse formulário no celular e testa o envio”.

## Paralelismo pelo chat

Em uma conversa nova, descreva as tarefas juntas. Por exemplo, “Revise os descontos do carrinho e a autorização de exportação. Enquanto isso, rode a suíte de testes e me avise se algum resultado ficar pendente”.

O coordenador separa as frentes independentes antes de montar um plano, delega em paralelo e informa o que precisa esperar. Pode agrupar tarefas pequenas e trabalhar em lotes conforme os recursos da sessão. Alterações que disputam os mesmos arquivos ou dependem uma da outra seguem em ordem. Dentro de um plano do Superpowers, o método de execução escolhido continua valendo.

Quando a ferramenta permite, testes, builds e lint demorados rodam em segundo plano. Enquanto uma frente aguarda revisão, as outras podem avançar. O coordenador deve conferir os resultados, repetir as verificações afetadas por mudanças e validar a integração antes de concluir.

A [política comum](profiles/execution.md) é instalada em `AGENTS.md` ou `CLAUDE.md`. Ela orienta o modelo em cada conversa. A quantidade de agentes depende da ferramenta, das permissões e dos recursos disponíveis. A delegação pode consumir mais tokens. O modo `-Check` confere a instalação sem iniciar conversas ou cobrar chamadas de modelo.

## Claude Code no WSL2 (opcional)

O perfil usa as mesmas 23 skills do WSL2, sem alterar as skills instaladas no Codex. O Superpowers é instalado separadamente pelo [marketplace oficial do projeto](https://github.com/obra/superpowers-marketplace), para usar as ferramentas e modelos do próprio Claude.

1. Instale primeiro o bundle do Codex no Windows, de modo que o Node e o Playwright do Windows estejam disponíveis.
2. Abra a extensão Claude Code na janela remota do VS Code e conclua seu login. Respeite as políticas da conta de trabalho e as permissões de plugins da organização.
3. Execute **`Instalar-Claude.cmd`** com dois cliques. Esse instalador atua somente no perfil do Claude no WSL.
4. Abra uma nova conversa do Claude Code e use o chat normalmente.

Use o PowerShell para incluir o Claude Code no WSL, escolher a distribuição ou verificar a instalação.

~~~powershell
# Codex no Windows e no WSL, mais Claude Code no WSL
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Claude -Distro archlinux

# Só Claude Code no WSL, quando o bundle do Windows já estiver instalado
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -ClaudeOnly -Distro archlinux

# Simulação ou verificação dos três perfis
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Claude -Distro archlinux -Simulate
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Claude -Distro archlinux -Check
~~~

As oito skills adaptadas são instaladas em `~/.claude/skills`. O instalador integra as mesmas regras de desenvolvimento ao `~/.claude/CLAUDE.md`, substituindo a seção Git Flow com esse título, e preserva as outras configurações em `~/.claude/settings.json`. As versões anteriores dos arquivos e skills substituídos ficam em `~/.claude/backups/skills-bundle-<data-hora>`. As skills e plugins corporativos existentes continuam disponíveis conforme as permissões da organização.

## Claude Code no Windows (opcional)

Instale o Claude Code nativo e faça login. A opção `-ClaudeWindows` acrescenta o Superpowers e a política de execução ao perfil nativo em `~/.claude/CLAUDE.md`. O perfil nativo não instala as oito skills locais do WSL nem as regras Git Flow. O Claude gerencia o registro do plugin.

No PowerShell, para configurar os quatro perfis juntos, use o comando abaixo. Acrescente `-Simulate` para ensaiar ou `-Check` para verificar.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Claude -ClaudeWindows -Distro archlinux
~~~

Por padrão o PowerShell inclui os dois perfis do Codex. Use `-ClaudeOnly -ClaudeWindows` para os dois perfis do Claude. Para configurar apenas o Claude Code do Windows, com Python 3.11+ na pasta do bundle, execute `python -B -X utf8 install_claude.py install --native-windows`. Troque `install` por `simulate` ou `check` conforme necessário.

## As 23 skills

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

### Git · 2 exclusivas do WSL

| Skill | Uso |
|---|---|
| [Branch Manager](skills/branch-manager/SKILL.md) | Git Flow com as branches de produção e desenvolvimento configuradas no projeto. |
| [Commit Message](skills/commit-message/SKILL.md) | Commits agrupados por objetivo, em inglês, com gitmoji e Conventional Commits. |

## O que muda no computador

- As skills locais vão para `~/.agents/skills` de cada ambiente. As duas de Git ficam em `~/.codex/skills` no Linux. O Superpowers vem do catálogo oficial do Codex. A cópia em `vendor/` serve para consulta da versão 7.1.0. Não copie essa pasta para as skills globais. O catálogo pode entregar uma versão mais nova.
- O instalador mescla as instruções em `~/.codex/AGENTS.md` e ajusta as opções de memória de `~/.codex/config.toml`. Preserva o modelo principal, opções alheias e instruções fora do bloco gerenciado. [Perfil Windows](profiles/windows/instructions.md) · [Perfil WSL](profiles/wsl/instructions.md).
- O Codex usa memória nativa no Windows e no WSL; o Claude Code usa a auto memory nativa no WSL. As memórias ficam separadas por ferramenta e ambiente. O instalador remove skills antigas do AI Memory e as guarda no backup local do perfil; os dados antigos em `~/.local/share/*-ai-memory` permanecem intactos e não são carregados.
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

Para atualizar, baixe a nova versão ou execute `git pull --ff-only` no clone e repita a instalação. Ao atualizar e verificar, acrescente `-Claude` para o Claude Code no WSL e `-ClaudeWindows` para o Claude Code no Windows. Pastas das skills de mesmo nome podem ser substituídas por inteiro. Para guardar personalizações, edite seu próprio fork.

**Backup e reversão.** No Codex, o instalador move os destinos locais substituídos e as skills antigas do AI Memory para `~/.codex/backups/skills-bundle-<data-hora>/`; no Claude Code, usa `~/.claude/backups/skills-bundle-<data-hora>/`. Os caminhos relativos à pasta do usuário são preservados. Confira o caminho exibido. Para desfazer, compare as versões, recupere os arquivos anteriores e remova somente as skills acrescentadas pelo bundle. Se os arquivos globais forem novos, retire o bloco entre os marcadores `codex-dev-bundle` e as regras de Git Flow adicionadas. O plugin é gerenciado separadamente em Plugins do Codex. Os dados antigos do AI Memory em `~/.local/share/*-ai-memory` não são alterados. Não publique backups de perfil.

| Problema | O que conferir |
|---|---|
| Distribuição errada ou Python ausente | Use `wsl.exe --list --verbose`, selecione a distribuição correta e instale Python 3.11+ e curl nela. |
| Motor do Codex não encontrado | Abra a extensão dentro da janela remota do VS Code, conclua o login e confirme que o app nativo já terminou de configurar o runtime. |
| Skills ausentes ou duplicadas | Aguarde a sincronização do catálogo, confira o plugin Superpowers, remova cópias manuais duplicadas e repita a verificação. |
| Uma etapa falhou depois de instalar a outra | Corrija a causa e execute novamente. Windows, WSL e catálogo não são uma única transação. |
| SHA-256 incorreto | Pare e confira a origem e a versão do arquivo. Não desative a validação. |
