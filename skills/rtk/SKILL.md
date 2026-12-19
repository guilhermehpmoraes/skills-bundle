---
name: rtk
description: Reduzir o volume de saídas de Git, busca, compilação e testes no desenvolvimento quando a saída esperada for longa. Consultar a economia local do RTK.
---

# RTK no Arch Linux
Use o binário local para filtrar comandos de leitura verbosos. Em Bash

    rtk="$HOME/.agents/skills/rtk/bin/rtk"
    "$rtk" git status
    "$rtk" git diff --stat
    "$rtk" gain

O último comando relata estimativas dos comandos processados pelo RTK. Elas não medem a conta do Codex. Ignore a sugestão de instalar hooks. Não instale proxy, daemon ou telemetria. Evite comandos com segredos, modificações, JSON consumido por scripts e comandos já curtos. Use a ferramenta original para examinar patches completos, logs decisivos e confirmar falhas. Preserve o código de saída. Nunca repita um comando com efeitos colaterais só para obter outra saída. Se o RTK não estiver disponível, prossiga normalmente.
