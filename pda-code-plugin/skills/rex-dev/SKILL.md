---
name: rex-dev
description: Start, check or stop a long-running process (dev server, bundler like Metro or Expo, watcher) in a minimized floating Rex pane over the user's current tab, so they can toggle it to watch and type into it. Use whenever something needs to keep running inside Rex ($REX_BLOCK is set), instead of a background Bash command.
---

# Dev servers in Rex

Long-running processes go in a floating pane labelled `dev:<role>` (`web`, `api`, `metro`...) in the Rex tab Claude runs in, never in a background Bash command. The pane starts minimized; the user toggles it over the tab. Each process gets its own role; several share one floating layer as rows of equal height.

1. **Command.** A "Dev servers" section in the project's CLAUDE.md or AGENTS.md wins. Otherwise use the `dev` script, then `start`, from `package.json`, with the package manager its lockfile points to (only npm needs `--` before script args). Expo is `npx expo start`, bare React Native is `npx react-native start`.
2. **Port.** Expo and React Native use 8081; everything else the tool's default or the project's configured port. Check it with `lsof -nP -iTCP:<port> -sTCP:LISTEN`. If something else holds it, say who (`lsof -a -p <pid> -d cwd`) and use the next free port; ask before stopping anything.
3. **Start**, from the project folder:
   ```sh
   <skill dir>/scripts/dev-pane.sh web -- pnpm dev --port 3000
   ```
   It prints `started <block>`, or `existing <block>` when that role's pane is already there; then check whether it's still running rather than starting a second one.
4. **Verify** with `rex capture -b <block> --trim` until it shows it's ready (a URL, "ready in", "Waiting on") or an error. Check again after changes rather than assuming it reloaded.
5. **Report** the role, the URL or port, and that the pane is minimized in this tab.

To restart: `rex send-key -b <block> ctrl+c`, capture to confirm it stopped, then `rex send -b <block> '<command>'` and `rex send-key -b <block> enter`. `dev-pane.sh <role>` alone prints an existing pane's block ID. Don't close panes the user may be using; ask first.
