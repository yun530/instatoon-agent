# content-critic Skill

## Overview
This skill implements the self-correction loop by providing specific, actionable feedback on generated content.

## Critique Rules
Refer to `/references/critique_rules.md` for specific criteria.

## Strategy
1. **Analyze**: The Critic reviews the draft against the rules.
2. **Delta Generation**: Instead of broad complaints, the Critic identifies specific lines or cuts to change.
3. **Instruction**: "Change X to Y because Z."
