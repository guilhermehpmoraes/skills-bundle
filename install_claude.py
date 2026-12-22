"""Install the WSL bundle's skills for Claude Code, with separate project memory."""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import install as bundle

PLUGIN = 'superpowers@superpowers-marketplace'
CLAUDE_SKILLS = bundle.names('wsl')


def find_claude():
    if exe := shutil.which('claude'):
        return exe
    options = list(Path.home().glob('.vscode-server/extensions/anthropic.claude-code-*-linux-x64/resources/native-binary/claude'))
    if options:
        return str(max(options, key=lambda path: path.stat().st_mtime))
    raise ValueError('Instale e abra Claude Code no VS Code conectado ao WSL2.')


def instructions(text):
    # The profile replaces the Git Flow section only, preserving other instructions.
    rules = (bundle.ROOT/'profiles/wsl/git-flow.md').read_text(encoding='utf-8').strip()
    section = re.compile(r'(?ms)^## Git branches \(git-flow\)[ \t]*\n.*?(?=^#{1,2} |\Z|^<!-- codex-dev-bundle:inicio -->)')
    if section.search(text):
        text = section.sub(rules + '\n\n', text, count=1)
    result = bundle.instructions(text, 'wsl')
    block_start = result.index(bundle.BEGIN)
    block_end = result.index(bundle.END) + len(bundle.END)
    block = result[block_start:block_end].replace('Desenvolvimento com Codex', 'Desenvolvimento com Claude Code')
    block = block.replace('Respeite pedidos de não registrar.',
                          'Respeite pedidos de não registrar. Use apenas o banco local do Claude (~/.local/share/claude-ai-memory), separado do Codex. Respeite as políticas de dados da organização.')
    return result[:block_start] + block + result[block_end:]


def settings(text):
    data = json.loads(text) if text.strip() else {}
    if not isinstance(data, dict):
        raise ValueError('settings.json do Claude precisa ser um objeto JSON.')
    data['autoMemoryEnabled'] = False
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'


def adapt(stage):
    """Adjust only host-specific paths and the memory store, not skill workflows."""
    for name in CLAUDE_SKILLS:
        folder = stage/name
        for md in folder.rglob('*.md'):
            # Markdown references use literal fallback paths for the Codex plugin.
            source = md.read_text(encoding='utf-8')
            adapted = source.replace('.agents/skills/', '.claude/skills/')
            if md.name == 'SKILL.md':
                adapted = adapted.replace('Perfil local do Codex', 'Perfil local do Claude Code')
                # A Claude skill can preauthorize Bash commands via allowed-tools.
                # Keep the caller's existing permission rules in force.
                adapted = re.sub(r'(?m)^allowed-tools:[^\n]*\n', '', adapted)
            if name == 'ai-memory':
                adapted = adapted.replace('codex-ai-memory', 'claude-ai-memory')
            if adapted != source:
                md.write_text(adapted, encoding='utf-8', newline='\n')
    scripts = stage/'ai-memory/scripts'
    memory = scripts/'notas.py'
    migrator = scripts/'migrate_native_memory.py'
    text = memory.read_text(encoding='utf-8')
    migration = migrator.read_text(encoding='utf-8')
    if '"codex-ai-memory"' not in text or '"codex-dev"' not in text:
        raise ValueError('Revise a integração nova do AI Memory antes de preparar o Claude.')
    if ('DATA_DIR_NAME = "codex-ai-memory"' not in migration or
            'WORKSPACE = "codex-dev"' not in migration or
            'AGENT_LABEL = "Codex"' not in migration):
        raise ValueError('Revise a migração de memória antes de preparar o Claude.')
    memory.write_text(text.replace('"codex-ai-memory"', '"claude-ai-memory"')
                      .replace('"codex-dev"', '"claude-dev"'), encoding='utf-8', newline='\n')
    migrator.write_text(migration.replace('DATA_DIR_NAME = "codex-ai-memory"',
                                          'DATA_DIR_NAME = "claude-ai-memory"')
                        .replace('WORKSPACE = "codex-dev"', 'WORKSPACE = "claude-dev"')
                        .replace('AGENT_LABEL = "Codex"', 'AGENT_LABEL = "Claude Code"'),
                        encoding='utf-8', newline='\n')


def plugin_list(exe):
    result = subprocess.run([exe, 'plugin', 'list', '--json'], check=True,
                            capture_output=True, text=True, timeout=60)
    return [p for p in json.loads(result.stdout) if p.get('id', '').split('@')[0] == 'superpowers']


def plugin_ready(exe, update=False):
    plugins = plugin_list(exe)
    if len(plugins) > 1:
        raise ValueError('Há múltiplas instalações de Superpowers no Claude.')
    if update:
        if not plugins:
            subprocess.run([exe, 'plugin', 'install', 'superpowers', '--marketplace',
                            'obra/superpowers-marketplace', '--scope', 'user', '--json'],
                           check=True, timeout=240)
        elif not plugins[0].get('enabled'):
            raise ValueError('Superpowers está desativado no Claude. Confira as políticas do seu workspace.')
        elif plugins[0]['id'] == PLUGIN:
            subprocess.run([exe, 'plugin', 'marketplace', 'update', 'superpowers-marketplace'],
                           check=True, timeout=240)
            subprocess.run([exe, 'plugin', 'update', PLUGIN, '--scope', 'user', '--json'],
                           check=True, timeout=240)
        plugins = plugin_list(exe)
    if len(plugins) != 1 or not plugins[0].get('enabled'):
        raise ValueError('Não foi possível confirmar Superpowers ativo no Claude.')
    path = Path(plugins[0]['installPath'])
    modules = sorted(p.parent.name for p in (path/'skills').glob('*/SKILL.md'))
    missing = set(bundle.SUPERPOWERS) - set(modules)
    if missing:
        raise ValueError('Módulos do Superpowers ausentes: ' + ', '.join(sorted(missing)))
    print(f"  Superpowers {plugins[0].get('version')}: {len(modules)} módulos ativos no plugin.")
    return modules


def config_changes(home, stage):
    changes = []
    for name, transform in [('CLAUDE.md', instructions), ('settings.json', settings)]:
        old = home/'.claude'/name
        contents = old.read_text(encoding='utf-8') if old.exists() else ''
        new = stage/name
        new.write_text(transform(contents), encoding='utf-8', newline='\n')
        new.chmod(0o600)
        changes.append((new, old))
    return changes


def prepare(home, stage, cache, windows_home):
    changes = config_changes(home, stage)
    bundle.prepare('wsl', stage, cache, windows_home)
    adapt(stage)
    bundle.smoke(stage, 'wsl')
    changes += [(stage/name, home/'.claude/skills'/name) for name in CLAUDE_SKILLS]
    return changes


def check(home, exe, simulate=False):
    skills = home/'.claude/skills'
    for name in CLAUDE_SKILLS:
        if not (skills/name/'SKILL.md').is_file():
            raise ValueError('Skill ausente no Claude: '+name)
    script = (skills/'ai-memory/scripts/notas.py').read_text(encoding='utf-8')
    if '"claude-ai-memory"' not in script or '"codex-ai-memory"' in script:
        raise ValueError('Banco de memória do Claude não está separado.')
    migration = (skills/'ai-memory/scripts/migrate_native_memory.py').read_text(encoding='utf-8')
    if ('DATA_DIR_NAME = "claude-ai-memory"' not in migration or
            'WORKSPACE = "claude-dev"' not in migration or
            'AGENT_LABEL = "Claude Code"' not in migration or
            'codex-ai-memory' in migration or 'codex-dev' in migration):
        raise ValueError('Migração de memória do Claude não está separada.')
    if json.loads((home/'.claude/settings.json').read_text(encoding='utf-8')).get('autoMemoryEnabled') is not False:
        raise ValueError('A memória automática nativa do Claude está ativa.')
    if 'Desenvolvimento com Claude Code' not in (home/'.claude/CLAUDE.md').read_text(encoding='utf-8'):
        raise ValueError('Perfil global do Claude ausente.')
    modules = bundle.SUPERPOWERS if simulate else plugin_ready(exe)
    duplicates = [s for s in modules if (skills/s/'SKILL.md').exists()]
    if duplicates:
        raise ValueError('Skills Superpowers duplicadas em ~/.claude/skills: '+ ', '.join(duplicates))
    print(f'  {len(CLAUDE_SKILLS)} skills locais e {len(modules)} skills Superpowers; memória independente.')
    if not simulate:
        bundle.smoke(skills, 'wsl')


def apply(home, exe, windows_home, simulate):
    with tempfile.TemporaryDirectory(prefix='.skills-claude-', dir=home) as folder:
        cache = Path(folder)
        stage = cache/'stage'
        stage.mkdir()
        changes = prepare(home, stage, cache, windows_home)
        if not simulate:
            plugin_ready(exe, update=True)
            # Plugin installation may have changed settings.json.
            changes[:2] = config_changes(home, stage)
        backup = home/'.claude/backups'/datetime.now().strftime('skills-bundle-%Y%m%d-%H%M%S-%f')
        bundle.publish(changes, home, backup)
        check(home, exe, simulate=simulate)
        if simulate:
            stage.mkdir(exist_ok=True)
            repeated = prepare(home, stage, cache, windows_home)
            if bundle.publish(repeated, home, backup):
                raise ValueError('Segunda instalação do Claude alterou o resultado.')
            print('  Simulação do Claude terminou sem mudanças no perfil real.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['install','check','simulate'])
    parser.add_argument('--windows-home', required=True)
    args = parser.parse_args()
    if os.name != 'posix' or platform.machine().lower() != 'x86_64' or os.geteuid() == 0 or not os.environ.get('WSL_INTEROP'):
        raise ValueError('Execute com usuário comum no WSL2 x86-64 e interoperabilidade ativa.')
    home = Path.home()
    custom = os.environ.get('CLAUDE_CONFIG_DIR')
    if custom and Path(custom).expanduser().resolve() != home/'.claude':
        raise ValueError('Este perfil usa a pasta padrão ~/.claude.')
    windows_home = Path(subprocess.check_output(['wslpath','-u',args.windows_home], text=True).strip())
    if not (windows_home/'.agents/skills/playwright-cli/cli/playwright-cli.js').is_file():
        raise ValueError('Instale primeiro o perfil Codex no Windows para disponibilizar o Playwright.')
    exe = find_claude()
    print('[claude-wsl]', args.mode, flush=True)
    if args.mode == 'check':
        check(home, exe)
    elif args.mode == 'simulate':
        with tempfile.TemporaryDirectory(prefix='claude-bundle-test-') as folder:
            apply(Path(folder), exe, windows_home, True)
    else:
        apply(home, exe, windows_home, False)


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        sys.exit(f'Erro: {error}')
