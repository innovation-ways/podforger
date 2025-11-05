# Virtual Environment Setup for PodForger

Modern Linux systems require virtual environments for Python packages (PEP 668). This guide shows how to set up PodForger in a virtual environment.

---

## Quick Start

```bash
# Navigate to project root
cd /path/to/podforger

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install CLI dependencies
pip install -r scripts/requirements.txt

# Verify installation
./podforger_cli.py --version
```

---

## Step-by-Step Guide

### 1. Create Virtual Environment

```bash
python3 -m venv venv
```

This creates a `venv/` directory with an isolated Python environment.

**What this does**:
- Creates `venv/bin/python` - isolated Python interpreter
- Creates `venv/lib/` - isolated package directory
- Creates `venv/bin/pip` - isolated package manager

### 2. Activate Virtual Environment

```bash
source venv/bin/activate
```

**After activation**, your terminal prompt will change:
```
(venv) zigas@Zigas-Desktop:/mnt/c/dev/sandbox/podforger$
```

The `(venv)` prefix indicates the virtual environment is active.

**What activation does**:
- Modifies `PATH` to use `venv/bin/python` first
- Modifies `PATH` to use `venv/bin/pip` first
- Sets `VIRTUAL_ENV` environment variable

### 3. Install Dependencies

```bash
pip install -r scripts/requirements.txt
```

**Expected output**:
```
Collecting click>=8.1.7
  Downloading click-8.1.7-py3-none-any.whl (...)
Collecting rich>=13.7.0
  Downloading rich-13.7.1-py3-none-any.whl (...)
Collecting httpx>=0.26.0
  Downloading httpx-0.27.0-py3-none-any.whl (...)
Collecting sqlalchemy>=2.0.25
  Downloading SQLAlchemy-2.0.28-cp312-cp312-manylinux_2_17_x86_64.whl (...)
Collecting asyncpg>=0.29.0
  Downloading asyncpg-0.29.0-cp312-cp312-manylinux_2_17_x86_64.whl (...)
...
Successfully installed asyncpg-0.29.0 click-8.1.7 httpx-0.27.0 rich-13.7.1 sqlalchemy-2.0.28 ...
```

### 4. Verify Installation

```bash
# Check CLI version
./podforger_cli.py --version
# Output: PodForger CLI, version 0.1.0

# Check Python packages
pip list | grep -E "(click|rich|httpx|sqlalchemy|asyncpg)"
```

Expected output:
```
asyncpg         0.29.0
click           8.1.7
httpx           0.27.0
rich            13.7.1
SQLAlchemy      2.0.28
```

---

## Daily Usage

### Every Time You Work on PodForger

**Activate the virtual environment first**:
```bash
cd /path/to/podforger
source venv/bin/activate
```

Then use the CLI normally:
```bash
./podforger_cli.py validate
./podforger_cli.py deploy
./podforger_cli.py status
```

### When You're Done

**Deactivate the virtual environment**:
```bash
deactivate
```

Your prompt will return to normal:
```
zigas@Zigas-Desktop:/mnt/c/dev/sandbox/podforger$
```

---

## Shell Aliases (Optional)

Add to your `~/.bashrc` or `~/.zshrc` for convenience:

```bash
# PodForger aliases
alias podforger='cd /mnt/c/dev/sandbox/podforger && source venv/bin/activate'
alias pf='cd /mnt/c/dev/sandbox/podforger && source venv/bin/activate && ./podforger_cli.py'
```

Then reload your shell:
```bash
source ~/.bashrc
```

Now you can use:
```bash
podforger          # Navigate and activate
pf validate        # Run CLI commands
pf status
```

---

## Automated Activation Script

Create a convenience script:

```bash
# Create activation script
cat > podforger.sh << 'EOF'
#!/bin/bash
cd /mnt/c/dev/sandbox/podforger
source venv/bin/activate
./podforger_cli.py "$@"
EOF

# Make executable
chmod +x podforger.sh

# Add to PATH
sudo ln -s /mnt/c/dev/sandbox/podforger/podforger.sh /usr/local/bin/podforger
```

Now you can run from anywhere:
```bash
podforger validate
podforger status
podforger generate-episode
```

---

## Troubleshooting

### Issue: "venv/bin/activate: No such file or directory"

**Symptom**:
```bash
$ source venv/bin/activate
bash: venv/bin/activate: No such file or directory
```

**Solution**: Create the virtual environment first
```bash
python3 -m venv venv
```

---

### Issue: "python3: command not found"

**Symptom**:
```bash
$ python3 -m venv venv
bash: python3: command not found
```

**Solution**: Install Python 3
```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
```

---

### Issue: "The virtual environment was not created successfully"

**Symptom**:
```bash
$ python3 -m venv venv
Error: The virtual environment was not created successfully because ensurepip is not available
```

**Solution**: Install python3-venv package
```bash
sudo apt install python3-venv
```

---

### Issue: Virtual environment not activating

**Symptom**:
```bash
$ source venv/bin/activate
$ echo $VIRTUAL_ENV
# Empty output
```

**Solution**: Check if you're in the correct directory
```bash
pwd  # Should show: /mnt/c/dev/sandbox/podforger
ls venv/bin/activate  # Should exist
```

---

### Issue: Wrong Python version in venv

**Symptom**:
```bash
(venv) $ python --version
Python 3.8.10  # Too old, need 3.11+
```

**Solution**: Specify Python version explicitly
```bash
deactivate
rm -rf venv
python3.11 -m venv venv  # Use specific version
source venv/bin/activate
```

Or install Python 3.11+:
```bash
sudo apt install python3.11 python3.11-venv
python3.11 -m venv venv
```

---

## VS Code Integration

If using VS Code, it will auto-detect the virtual environment.

### Manual Configuration

1. **Open Command Palette** (`Ctrl+Shift+P`)
2. **Select**: "Python: Select Interpreter"
3. **Choose**: `./venv/bin/python`

Or add to `.vscode/settings.json`:
```json
{
    "python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
    "python.terminal.activateEnvironment": true
}
```

---

## Git Configuration

Add to `.gitignore` (already done if using standard Python .gitignore):

```gitignore
# Virtual environment
venv/
.venv/
env/
ENV/

# Python cache
__pycache__/
*.py[cod]
*$py.class
```

---

## Virtual Environment Best Practices

### ✅ Do

- **Create one venv per project** (each project has its own `venv/`)
- **Activate before running CLI** (`source venv/bin/activate`)
- **Keep venv out of git** (add to `.gitignore`)
- **Update dependencies** periodically (`pip install --upgrade -r scripts/requirements.txt`)
- **Use requirements.txt** for reproducible installs

### ❌ Don't

- **Don't use system Python** for project packages
- **Don't commit venv/** to git (waste of space)
- **Don't forget to activate** before running commands
- **Don't mix system and venv packages**
- **Don't use `sudo pip`** when venv is active

---

## Updating Dependencies

### Update all packages
```bash
source venv/bin/activate
pip install --upgrade -r scripts/requirements.txt
```

### Update specific package
```bash
pip install --upgrade asyncpg
```

### Check outdated packages
```bash
pip list --outdated
```

---

## Recreating Virtual Environment

If venv becomes corrupted or you want a fresh start:

```bash
# Deactivate if active
deactivate

# Remove old venv
rm -rf venv

# Create new venv
python3 -m venv venv

# Activate
source venv/bin/activate

# Reinstall dependencies
pip install -r scripts/requirements.txt
```

---

## Alternative: Using pipx (For CLI-only usage)

If you only want to use PodForger as a CLI tool (not develop it):

```bash
# Install pipx
sudo apt install pipx
pipx ensurepath

# Install PodForger (when package is published)
pipx install podforger

# Use from anywhere
podforger validate
podforger status
```

**Note**: This approach is for when PodForger is published to PyPI. For development, use venv as described above.

---

## Summary

**Every session workflow**:
```bash
cd /mnt/c/dev/sandbox/podforger
source venv/bin/activate         # Activate venv
./podforger_cli.py <command>    # Use CLI
deactivate                       # When done (optional)
```

**One-time setup**:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r scripts/requirements.txt
```

**That's it!** Your PodForger CLI is now isolated from system Python and won't conflict with other projects.

---

**Document Version**: 1.0
**Last Updated**: 2025-10-26
**Tested On**: Ubuntu 22.04, Python 3.12
