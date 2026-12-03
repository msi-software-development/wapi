import type { Prisma } from '@prisma/client';

export function prismaJsonPath(field: string): NonNullable<Prisma.JsonFilterBase['path']> {
  const path = process.env.DATABASE_PROVIDER === 'mysql' ? `$.${field}` : [field];
  // Prisma generates a different path type for each database connector.
  return path as NonNullable<Prisma.JsonFilterBase['path']>;
}
