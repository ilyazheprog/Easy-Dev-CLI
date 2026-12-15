"""Easy Dev CLI - AI Code Weaver.

Консольный интерфейс для кодинга с настраиваемыми ИИ.
"""

import click

from . import __version__
from .commands.code_commands import code_group
from .commands.config_commands import config_group


@click.group()
@click.version_option(version=__version__, prog_name="easy-dev-cli")
def cli():
    """Easy Dev CLI - AI Code Weaver

    Консольный интерфейс для кодинга с настраиваемыми ИИ.
    """
    pass


# Добавление групп команд
cli.add_command(config_group, name="config")
cli.add_command(code_group)


@cli.command()
@click.argument("prompt")
def shell(prompt: str):
    """Интерактивный режим чата с выбранным ИИ."""
    click.echo("🚧 Интерактивный режим пока не реализован")
    click.echo(f"Получен промпт: {prompt}")


def main():
    """Точка входа для установленного пакета."""
    cli()


if __name__ == "__main__":
    cli()
