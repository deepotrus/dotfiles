zstyle ':omz:update' mode disabled  # disable automatic updates
ZSH_THEME="alanpeabody"

export ZSH="$HOME/.oh-my-zsh"
export PATH="${PATH}:${HOME}/.local/bin"
# scripts from the dotfiles repo, used in place (also set for the graphical
# session in ~/.xsessionrc); typeset -U drops the duplicates that creates
export PATH="${HOME}/.dotfiles/bin:${PATH}"
typeset -U path

# -------------- ALIASES --------------
alias ..="cd .."
alias ...="cd ../.."
alias sl="ls"
alias ks="ls"
alias hx="history | cut -c 8- | sort | uniq | fzf | tr -d '\n' | xclip -selection c"
alias h='cmd=$(history | cut -c 8- | sort | uniq | fzf) && [[ -n $cmd ]] && eval "$cmd"'
alias ytaudio="yt-dlp -x --no-playlist"
alias n="newsboat"
alias vivado="vivado -nolog -nojournal"
alias vim="nvim"
alias pwdc="pwd | xclip -selection clipboard"
alias o="xdg-open ."
alias ff="ssh popo@friendsfight.online"

# -------------- FUNCTIONS --------------

biggest() {
  du -ah --max-depth=1 "${2:-.}" | sort -rh | head -n $(( ${1:-10} + 1 ));
}

catmd() {
  local md_file="$1"
  pandoc --webtex "$md_file" -o /tmp/temp.html
  firefox /tmp/temp.html
}

launch_vivado() {
  . /tools/Xilinx/Vivado/2022.2/settings64.sh
  vivado -nolog -nojournal
}

# by choosing only the directory it will automatically chose a random image
wal-tile() {
  wal -n -i "$@" # -n is because feh is used for setting background already
  feh --bg-scale "$(< "${HOME}/.cache/wal/wal")"
}

# ------------- HISTORY MANAGEMENT ----------------
setopt histignorespace
setopt histignorealldups
setopt histreduceblanks
HISTORY_IGNORE="(ls|bg|fg|cd|exit|clear|h|htop|zsh)"

#source ~/.cache/wal/colors-tty.sh
(cat ~/.cache/wal/sequences &)

plugins=(git)
source $ZSH/oh-my-zsh.sh
export PATH="$HOME/vcpkg:$PATH"
export FINN_XILINX_PATH=/tools/Xilinx
export FINN_XILINX_VERSION=2022.2
export FINN_DOCKER_EXTRA="-e PYTEST_ADDOPTS=-pno:anyio"
