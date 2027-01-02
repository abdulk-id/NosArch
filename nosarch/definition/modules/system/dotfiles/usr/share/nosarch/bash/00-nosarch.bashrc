# shellcheck shell=bash
# Managed by NosArch
#
# NosArch's shell settings, sourced by /etc/bash.bashrc. ~/.bashrc runs afterwards, so what it sets wins. The prompt is
# set before each command line, so to use your own PS1 also `unset PROMPT_COMMAND`.

alias ls='ls --color=auto'
alias grep='grep --color=auto'

# History control
shopt -s histappend
HISTCONTROL=ignoreboth
HISTSIZE=32768
HISTFILESIZE="${HISTSIZE}"

# Autocompletion
if [[ ! -v BASH_COMPLETION_VERSINFO && -f /usr/share/bash-completion/bash_completion ]]; then
  source /usr/share/bash-completion/bash_completion
fi

# Input prompt customization
if [[ ! -v __git_printf_supports_v && -f /usr/share/git/completion/git-prompt.sh ]]; then
  source /usr/share/git/completion/git-prompt.sh
fi

GREEN='\[\e[1;32m\]'
BLUE='\[\e[1;34m\]'
RED='\[\e[1;31m\]'
RESET='\[\e[0m\]'

__set_prompt1() {
  local last_status=$?

  local status_color="$GREEN"
  (( last_status != 0 )) && status_color="$RED"

  #PS1='[\u@\h \W]\$ '
  PS1="${GREEN}\w${BLUE}\$(__git_ps1 ' (git %s)')${RESET}\n${status_color}\$${RESET} "
}

PROMPT_COMMAND=__set_prompt1
PS2="${GREEN}>${RESET} "



# Source all `.bashrc` files in `~/.bashrc.d/`
if [[ -d ~/.bashrc.d ]]; then
    for file in ~/.bashrc.d/*.bashrc; do
        [[ -r "$file" ]] && source "$file"
    done
fi

export PATH="$HOME/.local/bin:$PATH"
