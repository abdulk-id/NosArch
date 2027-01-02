# Managed by NosArch: the file the bash package ships, with NosArch's part appended.
#
# /etc/bash.bashrc
#

# If not running interactively, don't do anything
[[ $- != *i* ]] && return

# Prevent doublesourcing
if [[ -z "${BASHRCSOURCED}" ]] ; then
  BASHRCSOURCED="Y"
  # the check is bash's default value
  [[ "$PS1" = '\s-\v\$ ' ]] && PS1='[\u@\h \W]\$ '
  case ${TERM} in
    Eterm*|alacritty*|aterm*|foot*|gnome*|konsole*|kterm*|putty*|rxvt*|tmux*|xterm*)
      PROMPT_COMMAND+=('printf "\033]0;%s@%s:%s\007" "${USER}" "${HOSTNAME%%.*}" "${PWD/#$HOME/\~}"')
      ;;
    screen*)
      PROMPT_COMMAND+=('printf "\033_%s@%s:%s\033\\" "${USER}" "${HOSTNAME%%.*}" "${PWD/#$HOME/\~}"')
      ;;
  esac
fi

if [[ -r /usr/share/bash-completion/bash_completion ]]; then
  . /usr/share/bash-completion/bash_completion
fi

# === Added by NosArch ===
# Regular users only: these put directories a user can write, such as Homebrew's, on PATH.
if (( EUID >= 1000 )) && [[ -z "${NOSARCH_BASHRC_SOURCED-}" ]]; then
  NOSARCH_BASHRC_SOURCED="Y"
  for file in /usr/share/nosarch/bash/*.bashrc; do
    [[ -r "$file" ]] && . "$file"
  done
  unset file

  # A login shell reads ~/.bashrc only through a profile file. Without one, read it here.
  if shopt -q login_shell && [[ ! -e ~/.bash_profile && ! -e ~/.bash_login && ! -e ~/.profile && -r ~/.bashrc ]]; then
    . ~/.bashrc
  fi
fi
