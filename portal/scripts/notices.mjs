import { readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const packages = [
  ['React', 'react/LICENSE'],
  ['React DOM', 'react-dom/LICENSE'],
  ['Three.js', 'three/LICENSE'],
  ['Lucide', 'lucide-react/LICENSE'],
  ['Space Grotesk', '@fontsource-variable/space-grotesk/LICENSE'],
  ['Vazirmatn', '@fontsource-variable/vazirmatn/LICENSE'],
];
const notices = await Promise.all(packages.map(async ([name, path]) => {
  const license = await readFile(resolve(root, 'node_modules', path), 'utf8');
  return name + '\n' + '='.repeat(name.length) + '\n\n' + license.trim();
}));
await writeFile(resolve(root, 'public/third-party-notices.txt'), 'VOIDKERNEL portal — third party notices\n\n' + notices.join('\n\n\n') + '\n');
