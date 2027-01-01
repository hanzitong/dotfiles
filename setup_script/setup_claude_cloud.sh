#!/bin/bash

# Setup script for Claude Code cloud sessions (claude.ai/code).
# Links the self-made Claude Code rules, skills, etc. in this repo into ~/.claude of the cloud VM.
#
# Usage: paste these 4 lines into "Setup script" of the cloud environment.
#
#   #!/bin/bash
#   git clone --depth 1 https://github.com/hanzitong/dotfiles.git "$HOME/dotfiles"
#   bash "$HOME/dotfiles/setup_script/setup_claude_cloud.sh"
#   exit 0
#
# "exit 0" is needed because a cloud session can fail to start when its setup script fails.
#
# Not linked here, unlike setup_dotfiles.sh:
# - git, vim, tmux and VSCode settings: the cloud VM has its own git authentication and no editor.
#
# claude/settings.json is the same file as on local machines, so that the hooks are registered here too.
# Its other settings, such as the model, also apply to cloud sessions.
#
# Why the items are linked one by one:
# - Do not link the whole ~/.claude: Claude Code writes sessions, caches, etc. there,
#   and they would end up in this public repo.
# - Do not link the whole ~/.claude/skills: Claude saves the skills enabled on claude.ai
#   in ~/.claude/skills/synced, and they would end up in this repo too.
# - rules/, agents/, etc. could be linked as directories, but they are linked one by one
#   in the same way as setup_dotfiles.sh.

CLAUDE_DOTFILES_DIR=$HOME/dotfiles/dotfiles/claude
if [ ! -d "$CLAUDE_DOTFILES_DIR" ]; then
    echo "[FAIL] ${CLAUDE_DOTFILES_DIR} is not found"
    exit 1
fi

# globstar: make ** in rules/**/*.md match the rules in subdirectories (rules/cpp/, etc.)
# as well as the rules directly under rules/
shopt -s globstar

EXIT_CODE=0
echo "==== Start making symlink of Claude Code settings (${CLAUDE_DOTFILES_DIR})"
for claude_source_path in "$CLAUDE_DOTFILES_DIR"/CLAUDE.md "$CLAUDE_DOTFILES_DIR"/settings.json "$CLAUDE_DOTFILES_DIR"/rules/**/*.md "$CLAUDE_DOTFILES_DIR"/skills/* "$CLAUDE_DOTFILES_DIR"/agents/*.md "$CLAUDE_DOTFILES_DIR"/output-styles/*.md "$CLAUDE_DOTFILES_DIR"/hooks/*.py "$CLAUDE_DOTFILES_DIR"/hooks/README.md
do
    # Skip a file or glob pattern that does not exist in the repo
    if [ ! -e "$claude_source_path" ]; then
        continue
    fi

    claude_relative_path=${claude_source_path#"$CLAUDE_DOTFILES_DIR"/}
    mkdir -p "$(dirname "$HOME/.claude/$claude_relative_path")"

    # -f: replace an old link, so that this script can run again
    # -T: fail instead of creating the link inside an existing directory
    if ln -sfT "$claude_source_path" "$HOME/.claude/$claude_relative_path"; then
        echo "[SUCCESS] ${claude_relative_path}"
    else
        echo "[FAIL] ${claude_relative_path}"
        EXIT_CODE=1
    fi
done

# Broken links to files that were moved or removed in the repo
find "$HOME/.claude" -xtype l -lname "$CLAUDE_DOTFILES_DIR/*" -print -delete

exit $EXIT_CODE
