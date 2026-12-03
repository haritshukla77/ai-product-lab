# Mistral Chat App

A minimal web app with a chat interface that calls the Mistral API using the
official [`@mistralai/mistralai`](https://www.npmjs.com/package/@mistralai/mistralai)
SDK with the `mistral-small-latest` model. The API key stays on the server and
is never exposed to the browser.

## Prerequisites

- Node.js 22+ (developed on v22)
- A Mistral API key from [console.mistral.ai](https://console.mistral.ai)

## Install dependencies

```bash
npm install
```

## Configure the API key

```bash
cp .env.example .env
# then edit .env and set MISTRAL_API_KEY=your-key
```

## Run locally

```bash
npm start
```

Then open http://localhost:3000 in your browser.

Alternatively, without a `.env` file:

```bash
MISTRAL_API_KEY=your-key npm start
```

## How it works

- `server.js` — dependency-free Node HTTP server. Serves the static page from
  `public/` and exposes `POST /api/chat`, which forwards the conversation to
  the Mistral API with the server-side key.
- `public/index.html` — chat UI. Sends the full message history to
  `/api/chat` and renders the assistant's reply.
