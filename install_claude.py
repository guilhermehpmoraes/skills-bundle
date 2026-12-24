"""Install Claude Code's WSL bundle or the native Windows orchestration profile."""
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
    if exe := shutil.which('claude.exe' if os.name == 'nt' else 'claude'):
        return exe
    if os.name == 'nt':
        native = Path.home()/'.local/bin/claude.exe'
        if native.is_file():
            return str(native)
        pattern = '.vscode/extensions/anthropic.claude-code-*-win32-*/resources/native-binary/claude.exe'
    else:
        pattern = '.vscode-server/extensions/anthropic.claude-code-*-linux-x64/resources/native-binary/claude'
    options = list(Path.home().glob(pattern))
    if options:
        return str(max(options, key=lambda path: path.stat().st_mtime))
    if os.name == 'nt':
        raise ValueError('Instale a CLI do Claude Code no Windows ou a extensão local do VS Code.')
    raise ValueError('Instale e abra Claude Code no VS Code conectado ao WSL2.')


def instructions(text):
    # The profile replaces the Git Flow section only, preserving other instructions.
    rules = (bundle.ROOT/'profiles/wsl/git-flow.md').read_text(encoding='utf-8').strip()
    section = re.compile(r'(?ms)^## Git branches \(git-flow\)[ \t]*\n.*?(?=^#{1,2} |\Z|^<!-- codex-dev-bundle:inicio -->)')
    if section.search(text):
        text = section.sub(rules + '\n\n', text, count=1)
    result = bundle.instructions(text, 'wsl', agent='claude')
    block_start = result.index(bundle.BEGIN)
    block_end = result.index(bundle.END) + len(bundle.END)
    block = result[block_start:block_end].replace('Desenvolvimento com Codex', 'Desenvolvimento com Claude Code')
    block = block.replace('memória nativa do Codex', 'memória nativa do Claude Code')
    return result[:block_start] + block + result[block_end:]


def windows_instructions(text):
    block = (f'{bundle.BEGIN}\n## Desenvolvimento com Claude Code\n\n'
             'Para software, Superpowers é o único orquestrador. Respeite o pedido atual, '
             'as regras do repositório e as permissões existentes.\n\n'
             f'{bundle.execution_policy("claude")}\n{bundle.END}')
    return bundle.merge_block(text, block, 'CLAUDE.md')


def settings(text):
    data = json.loads(text) if text.strip() else {}
    if not isinstance(data, dict):
        raise ValueError('settings.json do Claude precisa ser um objeto JSON.')
    data['autoMemoryEnabled'] = True
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'


def adapt(stage):
    """Adjust only host-specific paths, not skill workflows."""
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
            if adapted != source:
                md.write_text(adapted, encoding='utf-8', newline='\n')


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


def config_changes(home, stage, native_windows=False):
    changes = []
    files = [('CLAUDE.md', windows_instructions)] if native_windows else [
        ('CLAUDE.md', instructions), ('settings.json', settings)]
    for name, transform in files:
        old = home/'.claude'/name
        contents = old.read_text(encoding='utf-8') if old.exists() else ''
        new = stage/name
        new.write_text(transform(contents), encoding='utf-8', newline='\n')
        new.chmod(0o600)
        changes.append((new, old))
    return changes


def prepare(home, stage, cache, windows_home, native_windows=False):
    changes = config_changes(home, stage, native_windows)
    if native_windows:
        return changes
    bundle.prepare('wsl', stage, cache, windows_home)
    adapt(stage)
    bundle.smoke(stage, 'wsl')
    changes += [(stage/name, home/'.claude/skills'/name) for name in CLAUDE_SKILLS]
    changes.append((None, home/'.claude/skills'/'ai-memory'))
    return changes


def check(home, exe, simulate=False, native_windows=False):
    profile = home/'.claude/CLAUDE.md'
    text = profile.read_text(encoding='utf-8')
    if native_windows:
        if windows_instructions(text) != text:
            raise ValueError('Perfil do Claude Code no Windows ausente ou desatualizado.')
        if not simulate:
            plugin_ready(exe)
        print('  Perfil de orquestração do Claude Code no Windows validado.')
        return
    skills = home/'.claude/skills'
    for name in CLAUDE_SKILLS:
        if not (skills/name/'SKILL.md').is_file():
            raise ValueError('Skill ausente no Claude: '+name)
    if (skills/'ai-memory').exists():
        raise ValueError('A skill AI Memory ainda está instalada no Claude.')
    if json.loads((home/'.claude/settings.json').read_text(encoding='utf-8')).get('autoMemoryEnabled') is not True:
        raise ValueError('A memória automática nativa do Claude está desativada.')
    if 'Desenvolvimento com Claude Code' not in text:
        raise ValueError('Perfil global do Claude ausente.')
    bundle.check_execution_policy(profile, agent='claude')
    modules = bundle.SUPERPOWERS if simulate else plugin_ready(exe)
    duplicates = [s for s in modules if (skills/s/'SKILL.md').exists()]
    if duplicates:
        raise ValueError('Skills Superpowers duplicadas em ~/.claude/skills: '+ ', '.join(duplicates))
    print(f'  {len(CLAUDE_SKILLS)} skills locais e {len(modules)} skills Superpowers; auto memory nativa ativa.')
    if not simulate:
        bundle.smoke(skills, 'wsl')


def apply(home, exe, windows_home, simulate, native_windows=False):
    with tempfile.TemporaryDirectory(prefix='.skills-claude-', dir=home) as folder:
        cache = Path(folder)
        stage = cache/'stage'
        stage.mkdir()
        changes = prepare(home, stage, cache, windows_home, native_windows)
        if not simulate:
            plugin_ready(exe, update=True)
            # Preserve changes to instructions and settings during plugin installation.
            refreshed = config_changes(home, stage, native_windows)
            changes[:len(refreshed)] = refreshed
        backup = home/'.claude/backups'/datetime.now().strftime('skills-bundle-%Y%m%d-%H%M%S-%f')
        bundle.publish(changes, home, backup)
        check(home, exe, simulate=simulate, native_windows=native_windows)
        if simulate:
            stage.mkdir(exist_ok=True)
            repeated = prepare(home, stage, cache, windows_home, native_windows)
            if bundle.publish(repeated, home, backup):
                raise ValueError('Segunda instalação do Claude alterou o resultado.')
            print('  Simulação do Claude terminou sem mudanças no perfil real.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['install','check','simulate'])
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--windows-home')
    target.add_argument('--native-windows', action='store_true')
    args = parser.parse_args()
    if args.native_windows:
        if os.name != 'nt':
            raise ValueError('Execute --native-windows no Windows nativo.')
    elif os.name != 'posix' or platform.machine().lower() != 'x86_64' or os.geteuid() == 0 or not os.environ.get('WSL_INTEROP'):
        raise ValueError('Execute com usuário comum no WSL2 x86-64 e interoperabilidade ativa.')
    home = Path.home()
    custom = os.environ.get('CLAUDE_CONFIG_DIR')
    if custom and Path(custom).expanduser().resolve() != home/'.claude':
        raise ValueError('Este perfil usa a pasta padrão ~/.claude.')
    windows_home = None
    if not args.native_windows:
        windows_home = Path(subprocess.check_output(['wslpath','-u',args.windows_home], text=True).strip())
        if not (windows_home/'.agents/skills/playwright-cli/cli/playwright-cli.js').is_file():
            raise ValueError('Instale primeiro o perfil Codex no Windows para disponibilizar o Playwright.')
    exe = None if args.native_windows and args.mode == 'simulate' else find_claude()
    print('[claude-windows]' if args.native_windows else '[claude-wsl]', args.mode, flush=True)
    if args.mode == 'check':
        check(home, exe, native_windows=args.native_windows)
    elif args.mode == 'simulate':
        with tempfile.TemporaryDirectory(prefix='claude-bundle-test-') as folder:
            apply(Path(folder), exe, windows_home, True, args.native_windows)
    else:
        apply(home, exe, windows_home, False, args.native_windows)


if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        sys.exit(f'Erro: {error}')
