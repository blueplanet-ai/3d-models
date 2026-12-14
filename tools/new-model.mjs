// Start a new exhibit from models/_template.
//   npm run new-model -- space-shuttle "Space Shuttle"
import { cpSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const [slug, title] = process.argv.slice(2);
if (!slug || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(slug)) {
  console.error('Usage: npm run new-model -- <slug> "<Title>"   (slug: lowercase words joined by hyphens)');
  process.exit(1);
}
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const dest = path.join(root, 'models', slug);
const exhibit = path.join(dest, 'exhibit.md');
const existed = existsSync(exhibit);
// Never overwrite: for a model already on the list, this only adds the missing folders and scripts.
cpSync(path.join(root, 'models', '_template'), dest, { recursive: true, force: false, errorOnExist: false });
if (existed) {
  console.log(`models/${slug}/ already had an exhibit.md, so it was kept. Added the template's other files.`);
  console.log('See models/_template/exhibit.md for every field you can fill in.');
  process.exit(0);
}
let text = readFileSync(exhibit, 'utf8').replace(/^# Copy this folder.*\n# The folder name.*\n/m, '');
if (title) text = text.replace('title: New model', `title: ${title}`);
writeFileSync(exhibit, text);
console.log(`Created models/${slug}/. Next: fill in exhibit.md, add renders, and export web/model.glb.`);
