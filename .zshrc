export ZSH="$HOME/.oh-my-zsh"

# Set name of the theme to load --- if set to "random", it will
# load a random theme each time Oh My Zsh is loaded, in which case,
# to know which specific one was loaded, run: echo $RANDOM_THEME
# See https://github.com/ohmyzsh/ohmyzsh/wiki/Themes
# ZSH_THEME="nanotech"
# ZSH_THEME="half-life"
# ZSH_THEME="robbyrussell"
# ZSH_THEME="sammy"
# ZSH_THEME="minimal"
# ZSH_THEME="trapd00r"
ZSH_THEME="arrow"
# ZSH_THEME="crunch"
# ZSH_THEME="amuse"
# ZSH_THEME="jnrowe"
# echo $RANDOM_THEME

plugins=(git)
source $ZSH/oh-my-zsh.sh

# User configuration

# For a full list of active aliases, run `alias`.
#
# Example aliases
# alias zshconfig="mate ~/.zshrc"
# alias ohmyzsh="mate ~/.oh-my-zsh"

####################################################################################################

# echo "\"----------------------------------------------\""
# echo "\"                                              \""
# echo "\"          Welcome my home na9a                \""
# echo "\"                                              \""
# echo "\"        How may i serve you today ? 🙇🏿‍        \""
# echo "\"                                              \""
# echo "\"----------------------------------------------\""

RED="\033[31m"
GREEN="\033[32m"
YELLOW="\033[33m"
BLUE="\033[34m"
CYAN="\033[36m"
ORANGE="\033[38;5;208m"
RESET="\033[0m"

echo -e "${ORANGE}\"-----------------------------------------------------\"${RESET}"
echo -e "${ORANGE}\"                                                     \"${RESET}"
echo -e "${ORANGE}\"${CYAN}                 Welcome my na9a                     ${ORANGE}\"${RESET}"
echo -e "${ORANGE}\"                                                     \"${RESET}"
echo -e "${ORANGE}\"${CYAN}           How may i serve you today ? 🙇🏿‍            ${ORANGE}\"${RESET}"
echo -e "${ORANGE}\"                                                     \"${RESET}"
echo -e "${ORANGE}\"      a'!  _,,_   a'!  _,,_     a'!  _,,_            \"${RESET}"
echo -e "${ORANGE}\"        \\_/    \    \\_/    \      \\_/    \           \"${RESET}"
echo -e "${ORANGE}\"         \, /-( /'-, \, /-( /'-,   \, /-( /'-,       \"${RESET}"
echo -e "${ORANGE}\"         //\ //\\     //\ //\\       //\ //\\           \"${RESET}"
echo -e "${ORANGE}\"                                                     \"${RESET}"
echo -e "${ORANGE}\"-----------------------------------------------------\"${RESET}"

####################################################################################################

alias ncc="cc -Wall -Wextra -Werror"

alias py='/opt/pyenv/shims/python3.14'
alias python='/opt/pyenv/shims/python3.14'
alias python3='/opt/pyenv/shims/python3.14'
alias pip='/opt/pyenv/shims/python3.14 -m pip'
alias na9a='source /opt/pyenv/versions/3.14.0/bin/activate'
alias tfi='deactivate'

