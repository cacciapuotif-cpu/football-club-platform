#!/bin/bash
#
# Install Git Hooks for Football Club Platform
#

set -e

echo "=================================================="
echo "🪝 Installing Git Hooks"
echo "=================================================="

# Check if we're in a git repository
if [ ! -d .git ]; then
    echo "❌ Not a git repository!"
    exit 1
fi

# Install pre-commit if not already installed
if ! command -v pre-commit &> /dev/null; then
    echo "📦 Installing pre-commit..."
    pip install pre-commit
fi

# Install the git hook scripts
echo "🔧 Installing pre-commit hooks..."
pre-commit install
pre-commit install --hook-type commit-msg

# Install additional custom hooks
echo "🔧 Installing custom hooks..."

# Pre-push hook for schema validation
cat > .git/hooks/pre-push <<'EOF'
#!/bin/bash
#
# Pre-push hook: Run critical checks before pushing
#

set -e

echo "🔍 Running pre-push checks..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "⚠️  Docker is not running. Skipping schema validation."
    exit 0
fi

# Check if backend container is running
if docker-compose ps backend | grep -q "Up"; then
    echo "✅ Validating database schema..."
    if ! docker-compose exec -T backend python scripts/check_schema.py; then
        echo "❌ Schema validation failed!"
        echo "   Fix schema issues before pushing."
        exit 1
    fi
else
    echo "⚠️  Backend container not running. Skipping schema validation."
fi

# Run tests if they exist
if [ -f "backend/pytest.ini" ]; then
    echo "🧪 Running critical tests..."
    if ! docker-compose exec -T backend pytest tests/ -m "not slow" --maxfail=3; then
        echo "❌ Tests failed!"
        echo "   Fix failing tests before pushing."
        exit 1
    fi
fi

echo "✅ All pre-push checks passed!"
exit 0
EOF

chmod +x .git/hooks/pre-push

# Create commit-msg hook for conventional commits
cat > .git/hooks/commit-msg <<'EOF'
#!/bin/bash
#
# Commit message hook: Validate conventional commit format
#

commit_msg=$(cat "$1")

# Conventional commit pattern
pattern="^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?: .{1,72}"

if ! echo "$commit_msg" | grep -qE "$pattern"; then
    echo "❌ Invalid commit message format!"
    echo ""
    echo "Commit messages must follow the Conventional Commits format:"
    echo "  <type>[optional scope]: <description>"
    echo ""
    echo "Types: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert"
    echo ""
    echo "Examples:"
    echo "  feat: add user authentication"
    echo "  fix(api): resolve database connection issue"
    echo "  docs: update installation guide"
    echo ""
    exit 1
fi
EOF

chmod +x .git/hooks/commit-msg

echo "=================================================="
echo "✅ Git hooks installed successfully!"
echo "=================================================="
echo ""
echo "Installed hooks:"
echo "  ✓ pre-commit (code formatting, linting, validation)"
echo "  ✓ commit-msg (conventional commits)"
echo "  ✓ pre-push (schema validation, tests)"
echo ""
echo "To run hooks manually:"
echo "  pre-commit run --all-files"
echo ""

exit 0
