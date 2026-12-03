# Git Hooks Configuration

This project uses [Husky](https://typicode.github.io/husky/) to automate code quality checks.

## Configured Hooks

### Pre-commit
- **File**: `.husky/pre-commit`
- **Runs**: `npx lint-staged`
- **Purpose**: Runs linting and automatic fixes only on modified files

### Pre-push
- **File**: `.husky/pre-push`
- **Runs**: `npm run build` + `npm run lint:check`
- **Purpose**: Checks that the project builds and has no lint errors before pushing

## Lint-staged Configuration

Configured in `package.json`:

```json
"lint-staged": {
  "src/**/*.{ts,js}": [
    "eslint --fix",
    "git add"
  ],
  "src/**/*.ts": [
    "npm run build"
  ]
}
```

## How It Works

1. **On commit**: Runs linting only on modified files
2. **On push**: Runs the full build and lint checks
3. **On errors**: Blocks the commit or push until the errors are fixed

## Useful Commands

```bash
# Skip hooks (not recommended)
git commit --no-verify
git push --no-verify

# Run linting manually
npm run lint

# Run the build manually
npm run build
```
