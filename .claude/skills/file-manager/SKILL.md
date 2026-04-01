# file-manager Skill

## Overview
This skill handles the organized storage of generated scripts and Deep Dive documents, and manages the `checkpoint.json` state.

## Scripts
- `save_all.py`: Saves both the Instatoon script and the Deep Dive content to their respective directories and updates the checkpoint.

## Checkpoint System
Managed via `checkpoint.json` at the project root.
States: `idle`, `analyzing`, `waiting_approval`, `generating`, `completed`.
