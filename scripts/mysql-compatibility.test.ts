import { PrismaClient } from '@prisma/client';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { test } from 'node:test';

import { prismaJsonPath } from '../src/utils/prisma-json-path';

test('MySQL supports tenant-scoped JSON filters, label upserts, and the WhatsApp cache', async () => {
  assert.equal(process.env.DATABASE_PROVIDER, 'mysql');
  const prisma = new PrismaClient();
  const suffix = randomUUID();
  const instanceIds: string[] = [];
  const remoteJid = `${suffix}@s.whatsapp.net`;

  try {
    for (const tenant of ['first', 'second']) {
      const instance = await prisma.instance.create({ data: { name: `ci-${tenant}-${suffix}` } });
      instanceIds.push(instance.id);
      await prisma.message.create({
        data: {
          instanceId: instance.id,
          key: { id: suffix, fromMe: false },
          message: { conversation: tenant },
          messageType: 'conversation',
          source: 'web',
          messageTimestamp: Math.floor(Date.now() / 1000),
        },
      });
      for (const name of ['original', 'updated']) {
        const label = await prisma.label.upsert({
          where: { labelId_instanceId: { labelId: suffix, instanceId: instance.id } },
          create: { labelId: suffix, instanceId: instance.id, name, color: '0' },
          update: { name },
        });
        assert.equal(label.name, name);
      }
    }

    const messages = await prisma.message.findMany({
      where: {
        instanceId: instanceIds[0],
        AND: [
          { key: { path: prismaJsonPath('id'), equals: suffix } },
          { key: { path: prismaJsonPath('fromMe'), equals: false } },
        ],
      },
    });
    assert.equal(messages.length, 1);
    assert.deepEqual(messages[0].message, { conversation: 'first' });

    const cached = await prisma.isOnWhatsapp.create({ data: { remoteJid, jidOptions: remoteJid, lid: 'lid' } });
    assert.equal(cached.lid, 'lid');
  } finally {
    try {
      await prisma.instance.deleteMany({ where: { id: { in: instanceIds } } });
      await prisma.isOnWhatsapp.deleteMany({ where: { remoteJid } });
    } finally {
      await prisma.$disconnect();
    }
  }
});
