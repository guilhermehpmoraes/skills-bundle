# Origem das skills

Revisões usadas para preparar as adaptações e conferir o conteúdo em 19/12/2026.

- [ai-memory · 3a2fbf1c](https://github.com/akitaonrails/ai-memory/tree/3a2fbf1c70a13be9c1bc7421a724f7a64854cf3c)
- [caveman · c5fea1e0](https://github.com/JuliusBrussee/caveman/tree/c5fea1e0b4f1a619f1c92f0ca5faa78d746bff97)
- [impeccable · 46fe6de8](https://github.com/pbakaus/impeccable/tree/46fe6de8d5e75961bf8c950f2b6126ca9044c7a6)
- [playwright-cli · d699ce8a](https://github.com/microsoft/playwright-cli/tree/d699ce8a1bab86b75e25caf3c465b821b1ca24a1)
- [ponytail · c0184881](https://github.com/DietrichGebert/ponytail/tree/c01848810e995f356b91dfcf5d1d24fa8c5dda67)
- [rtk · a73d9bb7](https://github.com/rtk-ai/rtk/tree/a73d9bb7546d175c1fcf2cf3bc9a0dd3e1bd6caa)
- [superpowers · 522986da](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195)
- [ui-ux-pro-max-skill · 8e8e3f93](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/8e8e3f93225267bf1e3fc11809c111a8e289f943)

O diretório `vendor/superpowers` guarda as 15 skills originais do plugin 7.1.0 para consulta. O instalador usa o catálogo oficial do Codex e, no perfil opcional Claude, o marketplace oficial do próprio Superpowers (obra/superpowers-marketplace). As versões dos executáveis e pacotes usados na instalação estão fixadas pelas URLs e SHA-256 em [artifacts.json](artifacts.json).

As integrações de Caveman, Ponytail, Impeccable, UI/UX Pro Max e Playwright CLI têm instruções adaptadas para o Codex e para os dois ambientes. A integração local com o AI Memory usa o protocolo MCP por entrada e saída padrão. O RTK usa a edição OSS. As licenças e os avisos dos projetos acompanham as respectivas pastas. O código do Playwright CLI para Windows inclui a entrada JavaScript do projeto da Microsoft. Os arquivos de dependências são obtidos do registro npm sem executar scripts de instalação.

`branch-manager` e `commit-message` são as skills pessoais de Git do perfil WSL. As demais regras de uso ficam em `profiles/`. A instalação não inclui histórico, dados de projetos, memórias, credenciais nem os arquivos completos de configuração da máquina de origem.

O perfil Claude Code reaproveita as mesmas fontes locais, adaptando caminhos de descoberta e mantendo um banco independente do AI Memory. As regras e arquivos gerenciados pelo Codex são preservados.
