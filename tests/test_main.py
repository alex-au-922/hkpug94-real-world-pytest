from click.testing import CliRunner
from main import cli

def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Pytest Workshop Demo CLI" in result.output

def test_github_command_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["github", "--help"])
    assert result.exit_code == 0
    # "USERNAME" is usually in caps in the usage line
    assert "USERNAME" in result.output
    assert "Get GitHub user info" in result.output
