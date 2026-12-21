"""Shell completion scripts for Bash, Zsh, and PowerShell."""
SCRIPTS = {
    "bash": r"""_commitwise_completion() {
  local cur prev commands
  COMPREPLY=()
  cur="${COMP_WORDS[COMP_CWORD]}"
  prev="${COMP_WORDS[COMP_CWORD-1]}"
  commands="config doctor completion profile history"
  if [[ ${COMP_CWORD} -eq 1 ]]; then
    COMPREPLY=( $(compgen -W "--help --version --ai-local --ai-online $commands" -- "$cur") )
  elif [[ "$prev" == "config" ]]; then
    COMPREPLY=( $(compgen -W "show path set validate reset" -- "$cur") )
  elif [[ "$prev" == "profile" ]]; then
    COMPREPLY=( $(compgen -W "list show use create delete" -- "$cur") )
  elif [[ "$prev" == "history" ]]; then
    COMPREPLY=( $(compgen -W "show clear" -- "$cur") )
  elif [[ "$prev" == "completion" ]]; then
    COMPREPLY=( $(compgen -W "bash zsh powershell" -- "$cur") )
  fi
}
complete -F _commitwise_completion commitwise
""",
    "zsh": r"""#compdef commitwise
_arguments '1:command:(--help --version --ai-local --ai-online config doctor completion profile history)' '*::arg:->args'
case $words[2] in
  config) _arguments '1:action:(show path set validate reset)' ;;
  profile) _arguments '1:action:(list show use create delete)' ;;
  history) _arguments '1:action:(show clear)' ;;
  completion) _arguments '1:shell:(bash zsh powershell)' ;;
esac
""",
    "powershell": r"""Register-ArgumentCompleter -CommandName commitwise -ScriptBlock {
  param($wordToComplete, $commandAst, $cursorPosition)
  $commands = @('--help','--version','--ai-local','--ai-online','config','doctor','completion','profile','history')
  $line = $commandAst.ToString()
  if ($line -match '\bconfig\s+\S*$') { $commands = @('show','path','set','validate','reset') }
  elseif ($line -match '\bprofile\s+\S*$') { $commands = @('list','show','use','create','delete') }
  elseif ($line -match '\bhistory\s+\S*$') { $commands = @('show','clear') }
  elseif ($line -match '\bcompletion\s+\S*$') { $commands = @('bash','zsh','powershell') }
  $commands | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
    [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
  }
}
"""
}
}
