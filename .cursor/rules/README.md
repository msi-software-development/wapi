# Evolution API Cursor Rules

This directory contains the Cursor IDE rules and settings for the Evolution API project.

## File Structure

### Core Files (alwaysApply: true)
- **`core-development.mdc`** - Core development principles
- **`project-context.mdc`** - Evolution API project context
- **`cursor.json`** - Cursor IDE settings

### Specialized Rules (alwaysApply: false)
These rules activate automatically when you work on matching files:

#### Application Layers
- **`specialized-rules/service-rules.mdc`** - Service patterns (`src/api/services/`)
- **`specialized-rules/controller-rules.mdc`** - Controller patterns (`src/api/controllers/`)
- **`specialized-rules/dto-rules.mdc`** - DTO patterns (`src/api/dto/`)
- **`specialized-rules/guard-rules.mdc`** - Guard patterns (`src/api/guards/`)
- **`specialized-rules/route-rules.mdc`** - Router patterns (`src/api/routes/`)

#### Types and Validation
- **`specialized-rules/type-rules.mdc`** - TypeScript definitions (`src/api/types/`)
- **`specialized-rules/validate-rules.mdc`** - Validation schemas (`src/validate/`)

#### Utilities
- **`specialized-rules/util-rules.mdc`** - Utility functions (`src/utils/`)

#### Integrations
- **`specialized-rules/integration-channel-rules.mdc`** - Channel integrations (`src/api/integrations/channel/`)
- **`specialized-rules/integration-chatbot-rules.mdc`** - Chatbot integrations (`src/api/integrations/chatbot/`)
- **`specialized-rules/integration-storage-rules.mdc`** - Storage integrations (`src/api/integrations/storage/`)
- **`specialized-rules/integration-event-rules.mdc`** - Event integrations (`src/api/integrations/event/`)

## Usage

### Cross-References
Core files reference specialized rules using the `@specialized-rules/file-name.mdc` syntax. When you work on a specific file, Cursor automatically loads the relevant rules.

### Usage Example
When you edit a file in `src/api/services/`, Cursor automatically:
1. Loads `core-development.mdc` (always active)
2. Loads `project-context.mdc` (always active)
3. Loads `specialized-rules/service-rules.mdc` (activated by the glob pattern)

### Code Standards
Each rules file contains:
- **Standard structures** - How to organize code
- **Naming patterns** - Naming conventions
- **Practical examples** - Sample code
- **Anti-patterns** - What to avoid
- **Tests** - How to test the code
- **Commit standards** - Conventional Commits with commitlint

## Cursor Configuration

The `cursor.json` file contains:
- Formatting settings
- Evolution API code standards
- Main project directories
- Integrations and technologies in use

## Maintenance

To keep the rules up to date:
1. Review new patterns in the code
2. Update the corresponding specialized rules
3. Keep examples in sync with the actual code
4. Document significant changes

## Technologies Covered

- **Backend**: Node.js 20+ + TypeScript 5+ + Express.js
- **Database**: Prisma ORM (PostgreSQL/MySQL)
- **Cache**: Redis + Node-cache
- **Queue**: RabbitMQ + Amazon SQS
- **Real-time**: Socket.io
- **Storage**: AWS S3 + Minio
- **Validation**: JSONSchema7
- **Logging**: Pino
- **WhatsApp**: Baileys + Meta Business API
- **Integrations**: Chatwoot, Typebot, OpenAI, Dify

## Project Structure

```
src/
├── api/
│   ├── controllers/     # Controllers (HTTP handlers)
│   ├── services/        # Business logic
│   ├── dto/            # Data Transfer Objects
│   ├── guards/         # Authentication/Authorization
│   ├── routes/         # Express routers
│   ├── types/          # TypeScript definitions
│   └── integrations/   # External integrations
│       ├── channel/    # WhatsApp channels (Baileys, Business API)
│       ├── chatbot/    # Chatbot integrations
│       ├── event/      # Event integrations
│       └── storage/    # Storage integrations
├── cache/              # Cache implementations
├── config/             # Configuration files
├── utils/              # Utility functions
├── validate/           # Validation schemas
└── exceptions/         # Custom exceptions
```

This rules system keeps code consistent and helps developers follow Evolution API's established standards.
