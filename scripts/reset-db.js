// Відновлює початкові демонстраційні дані: db.seed.json -> db.json.
// Запуск: npm run reset (JSON Server із режимом --watch підхопить зміни автоматично).
import { copyFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
copyFileSync(join(root, 'db.seed.json'), join(root, 'db.json'));
console.log('Демонстраційні дані відновлено: db.seed.json -> db.json');
