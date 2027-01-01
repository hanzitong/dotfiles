#!/bin/bash

# SessionStart hook for Claude Code cloud sessions (registered in dotfiles/claude/settings.json).
# Pulls this repo and links the Claude Code settings again, because a cloud environment reuses
# a snapshot taken after its setup script ran, and ~/dotfiles in the snapshot gets old.
#
# - Does nothing on local machines, where the user may be editing ~/dotfiles.
# - Always exits with 0, so that a failure here does not get in the way of the session.
# - stdout is read by Claude Code. Write only one JSON object there, and only when needed.

if [ "$CLAUDE_CODE_REMOTE" != "true" ]; then
    exit 0
fi

DOTFILES_DIR=$HOME/dotfiles
UPDATE_LOG_PATH=$HOME/.claude/update_claude_cloud.log

# Fail instead of waiting for a user name and password
export GIT_TERMINAL_PROMPT=0

commit_before_pull=$(git -C "$DOTFILES_DIR" rev-parse HEAD 2> /dev/null)

if ! git -C "$DOTFILES_DIR" pull --ff-only origin main > "$UPDATE_LOG_PATH" 2>&1; then
    echo '{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "Failed to update ~/dotfiles, so the rules and skills of this session may be old. Tell the user about it. The log is in ~/.claude/update_claude_cloud.log."}}'
    exit 0
fi

commit_after_pull=$(git -C "$DOTFILES_DIR" rev-parse HEAD)
if [ "$commit_before_pull" = "$commit_after_pull" ]; then
    exit 0
fi

if ! bash "$DOTFILES_DIR/setup_script/setup_claude_cloud.sh" >> "$UPDATE_LOG_PATH" 2>&1; then
    echo '{"hookSpecificOutput": {"hookEventName": "SessionStart", "reloadSkills": true, "additionalContext": "Updated ~/dotfiles, but failed to link some of the settings into ~/.claude. Tell the user about it. The log is in ~/.claude/update_claude_cloud.log."}}'
    exit 0
fi

# reloadSkills: skills are searched before this hook finishes, so search them again
echo '{"hookSpecificOutput": {"hookEventName": "SessionStart", "reloadSkills": true}}'
