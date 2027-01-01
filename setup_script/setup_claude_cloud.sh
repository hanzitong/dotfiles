#!/bin/bash

# Setup script for Claude Code cloud sessions (claude.ai/code).
# Links the self-made Claude Code rules, skills, etc. in this repo into ~/.claude of the cloud VM.
#
# Usage: paste these 4 lines into "Setup script" of the cloud environment.
#
#   #!/bin/bash
#   git clone --depth 1 https://github.com/hanzitong/dotfiles.git "$HOME/dotfiles" > /tmp/dotfiles_setup.log 2>&1
#   bash "$HOME/dotfiles/setup_script/setup_claude_cloud.sh"
#   exit 0
#
# "exit 0" is needed because a cloud session can fail to start when its setup script fails.
# It also hides failures, so check the log in the session:
#
#   cat /tmp/dotfiles_setup.log
#
# - The last line is "[RESULT] exit code: 0": all links were made.
# - There is no "[RESULT]" line: git clone failed, or this script did not run to the end.
#
# Not linked here, unlike setup_dotfiles.sh:
# - git, vim, tmux and VSCode settings: the cloud VM has its own git authentication and no editor.
# - claude/settings.json: it sets the model and hooks for local machines.

LOG_FILE=/tmp/dotfiles_setup.log
CLAUDE_DOTFILES_DIR=$HOME/dotfiles/dotfiles/claude

link_claude_settings() {
    if [ ! -d "$CLAUDE_DOTFILES_DIR" ]; then
        echo "[FAIL] ${CLAUDE_DOTFILES_DIR} is not found"
        return 1
    fi

    local link_status=0
    echo "==== Start making symlink of Claude Code settings (${CLAUDE_DOTFILES_DIR})"
    for claude_source_path in "$CLAUDE_DOTFILES_DIR"/CLAUDE.md "$CLAUDE_DOTFILES_DIR"/rules/*.md "$CLAUDE_DOTFILES_DIR"/skills/* "$CLAUDE_DOTFILES_DIR"/agents/*.md "$CLAUDE_DOTFILES_DIR"/output-styles/*.md "$CLAUDE_DOTFILES_DIR"/hooks/*.py "$CLAUDE_DOTFILES_DIR"/hooks/README.md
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
            link_status=1
        fi
    done

    return $link_status
}

# Append (-a), so that the output of "git clone" stays in the log
echo "==== $(date), HOME=${HOME}" | tee -a "$LOG_FILE"
link_claude_settings 2>&1 | tee -a "$LOG_FILE"
# The exit code of link_claude_settings, not of tee
EXIT_CODE=${PIPESTATUS[0]}
echo "[RESULT] exit code: ${EXIT_CODE}" | tee -a "$LOG_FILE"

exit "$EXIT_CODE"
