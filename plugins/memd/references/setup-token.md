# Missing or insufficient access

One token per server serves the whole machine. Compare what `memctl status` shows with the contract. In a project folder status shows the project's zone as the default. The request for a new token needs the token's own default zone and hidden projects: they show in `MEMD_URL=<server-base-url> memctl status` run in the home directory, with the contract's server as the URL. Compare: the project zone readable and, unless read-only, writable; the personal zone only with `personalScope`; `history_*` when `history` is true. When something is missing, fill out this request for the administrator, naming the token id from status when the machine has one:

```text
Server URL: <server-base-url>
Principal: <principal>
Token: <id of this machine's token to widen | "new, replacing <id>" | "new, for <device>">
Read zones: <for a token to widen, the zones to add; for a new one, every zone it must read>
Write zones: <the same for writing>
Default zone: <for a new one, the present token's default from status>
Hidden projects: <for a new one, the present token's hidden projects from status, or none>
History: <true|false>
```

The administrator widens an existing token with `memctl admin token-zones <id> --add <zones>` (`--add-read` for reading only), or issues one with `memctl admin token-new --principal "<principal>" --label "<device>" --read "<read-zones>" --write "<write-zones>" --default-zone "<zone>" [--deny "<prefixes>"] [--history] --admin=false`. History cannot be added to an existing token: it takes a new one. A new token replaces the machine's token for every project on that server, so its request carries everything status shows now (the zones read and written, the default zone, the hidden projects, history when the present token has it) together with what is added: a list of the additions alone would cut the other projects off. A new secret reaches the user through a secure channel, never the chat. Never run `memctl admin token-new` yourself, even when the user is the administrator: it prints the secret into the session. Give the user the command for a terminal of their own.

1. **Token.** When status reports `no token for <url>`, `memd is not configured`, or a config `written by memctl before v0.11`, or the administrator issued a new one, ask the user to run `memctl login <url>` in a terminal of their own. On an older config it converts it once and keeps the old file next to it; show the user what it printed. It asks for the token without echo, stores it only after the server accepts it, and makes it the machine's one token for that server, a folder set up earlier with its own included. Until `memctl status` succeeds, stop with **waiting for token**.
