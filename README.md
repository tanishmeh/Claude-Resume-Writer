# Claude Resume Writer

A full-stack web application that uses **Claude Code CLI** to automatically tailor your LaTeX resume for any job description. Paste a job posting, click Generate, and get a perfectly customized resume in seconds.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Flask](https://img.shields.io/badge/Flask-3.0+-green)
![Docker](https://img.shields.io/badge/Docker-supported-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

## What It Does

Claude Resume Writer takes your existing resume (LaTeX or PDF), a set of tailoring instructions, and a job description, then uses Claude to intelligently rewrite your resume to match the role. The output is a compilable `.tex` file and a rendered PDF, ready to submit.

### Use Cases

- **Job seekers** who apply to many roles and need each resume tailored to the specific job description
- **Career changers** who need to reframe their experience to match a new industry's terminology
- **Developers and engineers** who maintain their resume in LaTeX and want to automate the tailoring process
- **Anyone with a Claude Pro subscription** who wants to leverage Claude's intelligence for resume optimization

### Features

- **One-click resume tailoring** — paste a job description and generate a customized resume
- **LaTeX and PDF template support** — upload your resume as `.tex` or `.pdf`
- **Live streaming output** — watch Claude's response in real-time as it generates your resume
- **PDF preview** — view the compiled resume directly in the browser
- **Download options** — download the tailored resume as `.tex` or `.pdf`
- **Editable instructions** — customize exactly how Claude should tailor your resume
- **Model selection** — choose which Claude model to use (Sonnet, Opus, etc.)
- **Dark mode** — toggle between light and dark themes
- **Animated UI** — smooth transitions when generating and clearing results
- **Docker support** — one-click setup with Docker

## Requirements

- **Claude Code CLI** — installed and authenticated with a Claude Pro (or higher) subscription
- **macOS, Linux, or WSL** (Claude Code CLI requirement)
- **Docker Desktop** (for Docker setup) **or** Python 3.10+ and BasicTeX (for manual setup)

## Quick Start with Docker (Recommended)

The fastest way to get running — no need to install Python, TeX, or manage dependencies.

### 1. Install and Authenticate Claude Code CLI

Install the CLI:

```bash
npm install -g @anthropic-ai/claude-code
```

Log in (this opens your browser to authenticate):

```bash
claude login
```

Verify it's working:

```bash
claude -p "Hello" --output-format text
```

> You need an active **Claude Pro** (or higher) subscription — no API key required.

### 2. Install Docker Desktop

Download and install [Docker Desktop](https://www.docker.com/products/docker-desktop/). Make sure it's running before proceeding.

### 3. One-Click Setup

```bash
git clone https://github.com/YOUR_USERNAME/claude-resume-writer.git
cd claude-resume-writer
./docker-setup.sh
```

That's it. Open [http://localhost:5001](http://localhost:5001).

The setup script will:
1. Verify Docker is installed and running
2. Check that your Claude CLI is authenticated
3. Build the Docker image (Python + TeX Live + Claude CLI)
4. Start the container with your Claude auth mounted

### Docker Commands

```bash
docker compose up -d       # Start the app
docker compose down        # Stop the app
docker compose logs -f     # View logs
docker compose up --build  # Rebuild after code changes
```

> **Note:** The container mounts your `~/.claude` directory to authenticate with Claude. Your uploaded templates, generated output, and settings persist on your host machine.

---

## Manual Setup (Without Docker)

### 1. Install and Authenticate Claude Code CLI

Install the CLI:

```bash
npm install -g @anthropic-ai/claude-code
```

Log in (this opens your browser to authenticate):

```bash
claude login
```

Verify it's working:

```bash
claude -p "Hello" --output-format text
```

> You need an active **Claude Pro** (or higher) subscription — no API key required.

### 2. Install BasicTeX (for PDF compilation)

**macOS:**

```bash
brew install --cask basictex
```

After installation, add TeX to your PATH and install the required Helvetica font package:

```bash
eval "$(/usr/libexec/path_helper)"
sudo /Library/TeX/texbin/tlmgr update --self
sudo /Library/TeX/texbin/tlmgr install helvetic
```

**Linux (TeX Live):**

```bash
sudo apt-get install texlive-latex-base texlive-fonts-recommended texlive-fonts-extra
```

### 3. Clone and Set Up the Project

```bash
git clone https://github.com/YOUR_USERNAME/claude-resume-writer.git
cd claude-resume-writer
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Run the Application

```bash
python app.py
```

Open your browser to [http://localhost:5001](http://localhost:5001).

## How to Use

1. **Upload your resume** — On first launch, you'll be prompted to upload your resume template (`.tex` or `.pdf`). This is saved locally and reused for all future generations.

2. **Review instructions** — Click the Settings gear icon to view and edit the tailoring instructions. The default `instructions.txt` is optimized for ATS-friendly, one-page LaTeX resumes with Helvetica font, but you can customize it for your needs.

3. **Choose a model** — In Settings, select which Claude model to use (Sonnet is fast, Opus is thorough).

4. **Paste a job description** — Copy the full job posting into the Job Description text area.

5. **Generate** — Click "Generate Tailored Resume". The UI will animate and show Claude's live output. Once complete, the PDF preview appears on the right.

6. **Download** — Use the download buttons to save your tailored resume as `.tex` or `.pdf`.

7. **Clear** — Click Clear to reset the UI and start fresh with a new job description.

## Project Structure

```
claude-resume-writer/
├── app.py                 # Flask backend — API routes, Claude CLI integration, LaTeX compilation
├── instructions.txt       # Default tailoring instructions for Claude
├── requirements.txt       # Python dependencies
├── Dockerfile             # Docker image definition
├── docker-compose.yml     # Docker Compose configuration
├── docker-setup.sh        # One-click Docker setup script
├── templates/
│   └── index.html         # Main HTML template
├── static/
│   ├── css/
│   │   └── style.css      # Styles with dark mode support
│   └── js/
│       └── app.js         # Frontend logic — streaming, animations, settings
├── uploads/               # (gitignored) Stores your uploaded resume template
└── output/                # (gitignored) Generated resume files
```

## Configuration

### Tailoring Instructions

The `instructions.txt` file controls how Claude tailors your resume. The default instructions specify:

- Font, sizing, and ATS compliance rules
- Layout and spacing guidelines
- Section ordering and formatting
- Content tailoring strategies (keyword matching, summary rewriting)

Edit this file directly or through the Settings panel in the app to match your preferences.

### Model Selection

Available models can be selected in the Settings panel. Common choices:

| Model | Speed | Quality | Best For |
|-------|-------|---------|----------|
| `sonnet` | Fast | High | Quick iterations |
| `opus` | Slower | Highest | Final polished version |

## Troubleshooting

### "pdflatex not found"

Install BasicTeX and ensure it's on your PATH:

```bash
brew install --cask basictex
eval "$(/usr/libexec/path_helper)"
```

### "Font not loadable" / Missing Helvetica

Install the Helvetica font package:

```bash
sudo /Library/TeX/texbin/tlmgr install helvetic
```

### "Claude CLI timed out" or "Claude exited with code 1"

Ensure Claude Code CLI is installed and authenticated:

```bash
claude login
claude -p "Hello" --output-format text
```

### Port 5001 already in use

Kill the process using port 5001:

```bash
lsof -ti:5001 | xargs kill
```

### Resume doesn't fit on one page

Edit the instructions in Settings to adjust spacing, font size, or content density guidelines.

## License

MIT License. See [LICENSE](LICENSE) for details.
