# SecondSelf — GitHub Setup & Push Guide

## Prerequisites

Git is not currently installed on your system. Follow these steps to set up git and push to GitHub.

### Step 1: Install Git for Windows

1. Download Git for Windows from: https://git-scm.com/download/win
2. Run the installer with default settings
3. Restart your terminal/PowerShell after installation
4. Verify installation:
   ```powershell
   git --version
   ```

### Step 2: Create a GitHub Repository

1. Go to https://github.com/new
2. Sign in to your GitHub account
3. Repository name: `secondself` (or your preferred name)
4. Description: "A self-organizing personal knowledge brain: capture → classify → link → visualize → answer"
5. Choose: Public (to deploy to Streamlit Cloud later)
6. Do NOT initialize with README (we'll have one)
7. Click "Create repository"
8. Copy the repository URL (e.g., `https://github.com/yourusername/secondself.git`)

### Step 3: Initialize Git Locally & Push

After installing git, run these commands in PowerShell in your project directory:

```powershell
# Navigate to project directory
cd "c:\Users\arkma\OneDrive\Documents\Desktop\Second - Self"

# Initialize git repository
git init

# Configure git with your information
git config user.email "manavthakur991085@gmail.com"
git config user.name "Your Name"  # Replace with your name

# Stage all tracked files (respects .gitignore)
git add .

# Create initial commit
git commit -m "chore: initial commit - Phase 0 & 1 complete

- Phase 0: Foundation (repo structure, config, models, requirements)
- Phase 1: Capture Pipeline (CLI with text, link, file capture modes)
- 29 sample captures for testing and verification"

# Add remote (replace URL with your GitHub repo URL)
git remote add origin https://github.com/yourusername/secondself.git

# Verify remote
git remote -v

# Push to GitHub (you may be prompted for authentication)
git branch -M main
git push -u origin main
```

### Step 4: GitHub Authentication (First Time)

When you first push, git will ask for authentication. You have two options:

**Option A: Personal Access Token (Recommended)**
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Give it a name: "git-cli-access"
4. Select scopes: `repo`, `workflow`
5. Click "Generate token"
6. Copy the token
7. When git prompts for password, paste the token

**Option B: GitHub CLI (gh)**
```powershell
# Install gh (Windows Package Manager)
winget install GitHub.cli

# Authenticate
gh auth login
# Select: HTTPS, login with web browser
```

### Step 5: Verify Push Was Successful

```powershell
git log --oneline
# Should show your commits

git remote -v
# Should show your GitHub repo URLs
```

Then check your GitHub repository URL in the browser - all files should be there!

---

## Files That Will Be Pushed

### Core Project Files ✓
- `capture.py` — Phase 1 capture pipeline
- `config.py` — Configuration and paths
- `models.py` — Shared data models
- `requirements.txt` — Python dependencies
- `.env.example` — Example environment variables
- `.gitignore` — Git ignore rules
- `.streamlit/config.toml` — Streamlit theme configuration

### Documentation ✓
- `Problem_statement.md` — Project overview
- `architecture.md` — System design
- `implementation-plan.md` — Weekly build plan
- `edge-case.md` — Corner cases and risks

### Directories ✓
- `wiki/` — Organized knowledge base (PARA folders)
- `metadata/embeddings/` — Embeddings storage
- `static/` — Frontend assets

### Files That Will NOT Be Pushed ✗
- `.venv/` — Virtual environment (regenerable)
- `raw/` — Raw captures (user data, regenerable)
- `*.pyc`, `__pycache__/` — Python cache
- `.env` — Secrets
- `metadata/*.npy`, `metadata/*.log` — Generated files
- `test_captures.py`, `inspect_captures.py`, `verify_phase1.py` — Test files
- `sample_document.md` — Test file

---

## After Successful Push

Once pushed to GitHub, you can:

1. **Clone the repo elsewhere:**
   ```powershell
   git clone https://github.com/yourusername/secondself.git
   ```

2. **Deploy to Streamlit Cloud:**
   - Go to https://share.streamlit.io
   - Click "New app"
   - Select your GitHub repo
   - Branch: `main`
   - Main file path: `app.py`
   - Deploy! (needs `app.py` in Phase 4)

3. **Continue development:**
   ```powershell
   git add .
   git commit -m "feat: Phase 2 classification pipeline"
   git push
   ```

---

## Troubleshooting

**"Git is not recognized"**
- Git not installed → Follow Step 1 to install
- Close and reopen PowerShell after installation

**"fatal: not a git repository"**
- Run `git init` in your project directory

**"fatal: the current branch main does not have any upstream tracking information"**
- Use `git push -u origin main` (include the `-u` flag)

**"Authentication failed"**
- Use Personal Access Token instead of password (see Step 4A)
- Or use GitHub CLI (`gh auth login`)

---

## Next Steps

After pushing to GitHub:
1. Start Phase 2: Classification pipeline (`classify.py`)
2. Set up Groq API key for LLM integration
3. Implement embeddings and auto-linking
4. Continue through Phase 3 & 4
