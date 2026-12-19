---
name: rtk
description: Reduzir o volume de saídas de Git, busca, compilação e testes no desenvolvimento quando a saída esperada for longa. Consultar a economia local do RTK.
---

# RTK no Windows

Use o executável desta pasta pelo caminho absoluto, sem exigir ajustes no terminal do usuário. Para consultas extensas suportadas, prefixe o comando com o executável. Exemplos em PowerShell

    $rtk = "$HOME/.agents/skills/rtk/bin/rtk.exe"
    & $rtk git status
    & $rtk git diff --stat
    & $rtk gain

O último comando relata estimativas dos comandos processados pelo RTK. Elas não medem a conta do Codex. Ignore a sugestão de instalar hooks. Não instale proxy, daemon ou telemetria. Evite comandos com segredos, modificações, JSON consumido por scripts e comandos já curtos. Use a ferramenta original para examinar patches completos, logs decisivos e confirmar falhas. Preserve o código de saída. Nunca repita um comando com efeitos colaterais só para obter outra saída. Se o RTK não estiver disponível, prossiga normalmente.
