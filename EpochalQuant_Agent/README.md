# SmallBratt

A small Rust CLI chatbot with:

- provider abstraction
- short-term conversation memory
- simple personality state
- basic routing between Groq and OpenRouter
- optional Discord bot mode

## Run

Set environment variables:

```bash
export GROQ_API_KEY=...
export OPENROUTER_API_KEY=...
```

Optional:

```bash
export GROQ_MODEL=llama-3.3-70b-versatile
export OPENROUTER_MODEL=deepseek/deepseek-chat-v3-0324:free
```

Start the CLI bot:

```bash
cargo run
```

Type `exit` to quit.

## Discord

If `DISCORD_TOKEN` is set, the same binary starts in Discord mode instead of CLI mode:

```bash
export DISCORD_TOKEN=...
cargo run
```

Conversation state is stored per Discord channel, so each channel gets its own memory and personality state.

## Layout

```text
src/
├── main.rs
├── llm/
│   ├── mod.rs
│   ├── base.rs
│   ├── groq.rs
│   └── openrouter.rs
└── core/
    ├── agent.rs
    ├── memory.rs
    ├── mod.rs
    ├── personality.rs
    └── router.rs
```
