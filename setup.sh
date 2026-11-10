#!/bin/bash
DOTFILES_REPO="https://github.com/Dna9a/dotfiles.git"
DOTFILES_DIR="$HOME/.dotfiles"
GIT_NAME="Dna9a"
GIT_EMAIL="youssefabied12@gmail.com"

say() { printf "\n\033[1;32m==> %s\033[0m\n" "$1"; }

say "Fetching dotfiles"
if [ -d "$DOTFILES_DIR" ]; then
    git -C "$DOTFILES_DIR" pull
else
    git clone "$DOTFILES_REPO" "$DOTFILES_DIR"
fi

# 2. Symlink configs (backs up existing ones)
say "Linking configs"
for f in .zshrc .vimrc .bashrc_extra; do
    [ -f "$DOTFILES_DIR/$f" ] || continue
    [ -e "$HOME/$f" ] && [ ! -L "$HOME/$f" ] && mv "$HOME/$f" "$HOME/$f.bak"
    ln -sf "$DOTFILES_DIR/$f" "$HOME/$f"
done

# 3. Git config
say "Configuring git"
git config --global user.name "$GIT_NAME"
git config --global user.email "$GIT_EMAIL"
git config --global core.editor vim

# 4. SSH key
say "Checking SSH key"
if [ ! -f "$HOME/.ssh/id_ed25519" ]; then
    ssh-keygen -t ed25519 -C "$GIT_EMAIL" -f "$HOME/.ssh/id_ed25519" -N ""
    echo "Add this public key to GitHub:"
    cat "$HOME/.ssh/id_ed25519.pub"
fi

# 5. Oh My Zsh (unattended, no sudo needed)
if [ ! -d "$HOME/.oh-my-zsh" ]; then
    say "Installing Oh My Zsh"
    RUNZSH=no CHSH=no KEEP_ZSHRC=yes sh -c \
      "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
fi

# 6. VS Code extensions
if command -v code >/dev/null && [ -f "$DOTFILES_DIR/extensions.txt" ]; then
    say "Installing VS Code extensions"
    while read -r ext; do
        [ -n "$ext" ] && code --install-extension "$ext" >/dev/null 2>&1
    done < "$DOTFILES_DIR/extensions.txt"
fi

# 6b. VS Code settings
say "Linking VS Code settings"
mkdir -p "$HOME/.config/Code/User"
for f in settings.json keybindings.json; do
    [ -f "$DOTFILES_DIR/vscode/$f" ] && ln -sf "$DOTFILES_DIR/vscode/$f" "$HOME/.config/Code/User/$f"
done

# 7. Use zsh automatically (chsh usually isn't allowed on school machines)
grep -q "exec zsh" "$HOME/.bashrc" 2>/dev/null || \
    echo '[ -t 1 ] && command -v zsh >/dev/null && exec zsh' >> "$HOME/.bashrc"

say "Done my dear Camel! Try and open a new terminal. 🐪"
