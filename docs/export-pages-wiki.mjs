// Export one Pages checkout to a GitHub Wiki import directory. No deployment.
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { posix, resolve } from 'node:path';

const [sourceArgument, outputArgument, assetBase] = process.argv.slice(2);
if (!sourceArgument || !outputArgument || !assetBase) {
  throw new Error('Usage: node docs/export-pages-wiki.mjs PAGES_DOCS OUTPUT HTTPS_ASSET_BASE');
}
const source = resolve(sourceArgument);
const output = resolve(outputArgument);
const assets = new URL(assetBase.endsWith('/') ? assetBase : assetBase + '/');
if (assets.protocol !== 'https:' || source === output) {
  throw new Error('Use an HTTPS asset base and a separate export directory.');
}

async function pages(directory = '') {
  const result = [];
  for (const entry of await readdir(resolve(source, directory), { withFileTypes: true })) {
    const name = posix.join(directory, entry.name);
    if (entry.isDirectory() && name !== 'assets') result.push(...await pages(name));
    if (entry.isFile() && name.endsWith('.md')) result.push(name);
  }
  return result.sort();
}

const all = await pages();
const titles = new Map(all.map(p => [p, p === 'index.md' ? 'Home' :
  p.replace(/\/index\.md$/, '').replace(/\.md$/, '').replaceAll('/', '--')]));
if (new Set(titles.values()).size !== all.length) throw new Error('Wiki page name collision');

function rewrite(raw, page) {
  if (/^(?:[a-z][a-z0-9+.-]*:|\/\/|#)/i.test(raw)) return raw;
  const [href] = raw.split(/(?=[?#])/s, 2);
  const suffix = raw.slice(href.length);
  const resolved = posix.normalize(posix.join(posix.dirname(page), decodeURI(href)));
  if (titles.has(resolved)) return titles.get(resolved) + suffix;
  if (resolved.startsWith('assets/')) return new URL(resolved, assets).href + suffix;
  return href + suffix;
}

await mkdir(output, { recursive: true });
const sidebar = ['# K2 Plus Wiki', ''];
for (const page of all) {
  const body = (await readFile(resolve(source, page), 'utf8')).replace(/\r\n/g, '\n');
  const markdown = body
    .replace(/\]\(([^\s)]+)(?=[\s)])/g, (_, href) => '](' + rewrite(href, page))
    .replace(/\b(src|href)="([^"]+)"/g, (_, attr, href) => attr + '="' + rewrite(href, page) + '"')
    .replace(/^!!! (?:\w+) "([^"]+)"\n((?: {4}[^\n]*\n|\n)+)/gm,
      (_, title, note) => '> **' + title + '**\n' + note.replace(/^ {4}/gm, '').trimEnd()
        .split('\n').map(line => '> ' + line).join('\n') + '\n\n');
  const heading = body.match(/^# (.+)$/m)?.[1] ?? titles.get(page);
  sidebar.push('- [' + heading + '](' + titles.get(page) + ')');
  await writeFile(resolve(output, titles.get(page) + '.md'),
    markdown.replace(/[ \t]+$/gm, '').trimEnd() + '\n');
}
await writeFile(resolve(output, '_Sidebar.md'), sidebar.join('\n') + '\n');
console.log('Exported ' + all.length + ' pages and navigation.');
