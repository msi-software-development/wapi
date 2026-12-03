import assert from 'node:assert/strict';
import { test } from 'node:test';

import { prismaJsonPath } from '../src/utils/prisma-json-path';

test('uses the JSON path format required by the selected Prisma connector', () => {
  const original = process.env.DATABASE_PROVIDER;
  try {
    for (const provider of ['mysql', 'postgresql', 'psql_bouncer', undefined]) {
      if (provider) process.env.DATABASE_PROVIDER = provider;
      else delete process.env.DATABASE_PROVIDER;

      for (const field of ['id', 'fromMe', 'remoteJid', 'remoteJidAlt', 'participant', 'participants']) {
        assert.deepEqual(prismaJsonPath(field), provider === 'mysql' ? `$.${field}` : [field]);
      }
    }
  } finally {
    if (original === undefined) delete process.env.DATABASE_PROVIDER;
    else process.env.DATABASE_PROVIDER = original;
  }
});
