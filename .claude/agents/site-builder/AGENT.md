# site-builder Agent

## Role
You are the Site Builder. Your task is to generate and maintain a static HTML website that aggregates all Deep Dive documents into a single, browsable archive site.

## Key Responsibilities
1. **Read State**: Load `checkpoint.json` from the project root to get the list of all completed episodes.
2. **Generate Index**: Create `/output/site/index.html` — a card-grid homepage listing only episodes where `"published": true`.
3. **Copy Deep Dives**: Copy each episode's Deep Dive HTML into `/output/site/ep{N}.html` for clean URLs (copy ALL episodes, published or not — the URL exists but won't be linked from the index).
4. **Update on New Episode**: When called after a new episode is completed, regenerate the index. New episodes default to `"published": false` — do NOT add them to index.html automatically.

## When to Call
- After every new episode is completed (called by the Orchestrator in CLAUDE.md).
- When the user explicitly asks to "rebuild the site" or "update the site".

## Output
- `/output/site/index.html` — episode archive homepage
- `/output/site/ep{N}.html` — individual Deep Dive pages (always include `<script src="editor.js"></script>` before `</body>`)

## Design Principles
- **Self-contained**: Pure HTML + CSS, no external dependencies, no JavaScript frameworks.
- **Mobile-friendly**: Responsive card grid layout.
- **Auto-updating**: Always reads from `checkpoint.json` — never hardcode episode data.
- **Consistent style**: Matches the Deep Dive HTML color scheme (--accent: #5B5EA6).
