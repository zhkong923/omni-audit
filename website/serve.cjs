// Loopback preview of the reviewed export. No directory listings or uploads.
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const manifest = require('./manifest.json');

const pins = require('./publications.json');
const crypto = require('node:crypto');
const root = fs.realpathSync(path.resolve(process.argv[2], 'omni-audit'));
if (Object.keys(pins).length) {
  for (const name of ['paper.pdf', 'supplementary.pdf']) {
    const file = path.join(root, name);
    if (fs.realpathSync(file) !== file ||
        crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex') !== pins[name]) {
      throw Error('Unverified publication');
    }
    manifest[name] = pins[name];
  }
}
const mount = '/omni-audit/';
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.jpg': 'image/jpeg',
  '.mp4': 'video/mp4',
  '.pdf': 'application/pdf',
  '.vtt': 'text/vtt'
};

http.createServer((req, res) => {
  if (!['GET', 'HEAD'].includes(req.method)) return res.writeHead(405).end();
  const url = req.url.split('?')[0];
  if (!url.startsWith(mount)) return res.writeHead(404).end();
  const name = url.slice(mount.length) || 'index.html';
  if (!Object.hasOwn(manifest, name)) return res.writeHead(404).end();
  const file = path.join(root, name);
  if (!fs.existsSync(file) || fs.realpathSync(file) !== file) return res.writeHead(404).end();
  const size = fs.statSync(file).size;
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
  let start = 0;
  let end = size - 1;
  if (range) {
    if (!range[1]) start = Math.max(0, size - Number(range[2]));
    else {
      start = Number(range[1]);
      if (range[2]) end = Math.min(Number(range[2]), end);
    }
    if (start > end) return res.writeHead(416, {'Content-Range': 'bytes */' + size}).end();
    res.setHeader('Content-Range', 'bytes ' + start + '-' + end + '/' + size);
  }
  res.setHeader('Accept-Ranges', 'bytes');
  res.setHeader('Content-Type', types[path.extname(file)]);
  res.writeHead(range ? 206 : 200, {'Content-Length': end - start + 1});
  if (req.method === 'HEAD') return res.end();
  const stream = fs.createReadStream(file, {start, end});
  stream.on('error', () => res.destroy());
  res.on('close', () => stream.destroy());
  stream.pipe(res);
}).listen(Number(process.argv[3]), '127.0.0.1');
