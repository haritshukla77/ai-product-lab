import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Mistral } from '@mistralai/mistralai';

const PORT = process.env.PORT || 3000;
const MODEL = 'mistral-small-latest';

if (!process.env.MISTRAL_API_KEY) {
  console.error('Error: MISTRAL_API_KEY is not set. Create a .env file (see .env.example) or export it.');
  process.exit(1);
}

const client = new Mistral({ apiKey: process.env.MISTRAL_API_KEY });

const publicDir = join(fileURLToPath(new URL('.', import.meta.url)), 'public');

const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
};

async function handleChat(req, res) {
  let body = '';
  for await (const chunk of req) body += chunk;

  let messages;
  try {
    const parsed = JSON.parse(body || '{}');
    messages = parsed.messages;
  } catch {
    res.writeHead(400, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Invalid JSON body.' }));
    return;
  }

  if (!Array.isArray(messages) || messages.length === 0) {
    res.writeHead(400, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Body must include a non-empty "messages" array.' }));
    return;
  }

  try {
    const completion = await client.chat.complete({
      model: MODEL,
      messages,
    });
    const reply = completion.choices?.[0]?.message?.content ?? '';
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ reply }));
  } catch (err) {
    console.error('Mistral API error:', err.message);
    res.writeHead(502, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'The Mistral API request failed. Check the server logs.' }));
  }
}

const server = createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);

  if (url.pathname === '/api/chat' && req.method === 'POST') {
    await handleChat(req, res);
    return;
  }

  if (req.method !== 'GET') {
    res.writeHead(405).end();
    return;
  }

  const path = normalize(url.pathname).replace(/^(\.\.[/\\])+/, '');
  const filePath = join(publicDir, path === '/' ? 'index.html' : path);

  try {
    const content = await readFile(filePath);
    res.writeHead(200, { 'Content-Type': mimeTypes[extname(filePath)] || 'application/octet-stream' });
    res.end(content);
  } catch {
    res.writeHead(404, { 'Content-Type': 'text/plain' });
    res.end('Not found');
  }
});

server.listen(PORT, () => {
  console.log(`Chat app running at http://localhost:${PORT}`);
});
