"""CLI script for the precinct_ties package. This will be called on the command line"""

import click

from precinct_ties.precinct_ties import hello_world


@click.command()
@click.option("--message", prompt="message", help="Type a message to say")
@click.version_option()
def precinct_ties_cli(message):
    """Example script. This function is referenced in setup.cfg"""
    click.echo(hello_world(message))
