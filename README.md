# Claude Resume Writer

A full-stack web application that uses **Claude Code CLI** to automatically tailor your LaTeX resume for any job description. Paste a job posting, click Generate, and get a perfectly customized resume in seconds.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Flask](https://img.shields.io/badge/Flask-3.0+-green)
![Docker](https://img.shields.io/badge/Docker-required-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

## What It Does

Claude Resume Writer takes your existing resume (LaTeX or PDF), a set of tailoring instructions, and a job description, then uses Claude to intelligently rewrite your resume to match the role. The output is a compilable `.tex` file and a rendered PDF, ready to submit.

### Features

- **One-click resume tailoring** — paste a job description and generate a customized resume
- **LaTeX and PDF template support** — upload your resume as `.tex` or `.pdf`
- **Live streaming output** — watch Claude's response in real-time as it generates your resume
- **PDF preview** — view the compiled resume directly in the browser
- **Download options** — download the tailored resume as `.tex` or `.pdf`
- **Editable instructions** — customize exactly how Claude should tailor your resume
- **Model selection** — choose which Claude model to use (Sonnet, Opus, etc.)
- **Dark mode** — toggle between light and dark themes
- **Browser-based OAuth login** — authenticate with your Claude account directly in the app (no terminal auth needed)

## Requirements

- **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** — must be installed and running
- **Claude Pro subscription** (or higher) — required for Claude Code access

## Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/claude-resume-writer.git
cd claude-resume-writer
chmod +x docker-setup.sh
./docker-setup.sh
```

The setup script will:
1. Verify Docker is installed and running
2. Create default config files if missing
3. Build the Docker image (Python + TeX Live + Claude CLI)
4. Start the container

Once complete, open **[http://localhost:5001](http://localhost:5001)**.

### First-Time Login

On your first visit, you'll be redirected to a login page:

1. Click **"Sign in with Claude"**
2. You'll be redirected to Claude's OAuth page — sign in with your Claude account
3. After authorizing, you'll be automatically redirected back to the app
4. You're now authenticated and can start generating resumes

Authentication is persisted in a Docker volume, so you only need to log in once.

### Docker Commands

```bash
docker compose up -d        # Start the app
docker compose down         # Stop the app
docker compose logs -f      # View logs
docker compose up --build   # Rebuild after code changes
./docker-setup.sh           # Full setup (build + start)
```

## How to Use

1. **Upload your resume** — You'll be prompted to upload your resume template (`.tex` or `.pdf`). This is saved and reused for all future generations.

2. **Review instructions** — Click the Settings gear icon to view and edit the tailoring instructions. The default instructions are optimized for ATS-friendly, one-page LaTeX resumes, but you can customize them for your needs.

3. **Choose a model** — In Settings, select which Claude model to use.

4. **Paste a job description** — Copy the full job posting into the Job Description text area.

5. **Generate** — Click **"Generate Tailored Resume"**. The UI will animate and show Claude's live output. Once complete, the PDF preview appears on the right.

6. **Download** — Use the download buttons to save your tailored resume as `.tex` or `.pdf`.

## Project Structure

```
claude-resume-writer/
├── app.py                 # Flask backend — API routes, OAuth, Claude CLI integration, LaTeX compilation
├── instructions.txt       # Tailoring instructions for Claude (gitignored, created on first run)
├── requirements.txt       # Python dependencies
├── Dockerfile             # Docker image definition
├── docker-compose.yml     # Docker Compose configuration
├── docker-setup.sh        # One-click Docker setup script
├── templates/
│   ├── index.html         # Main HTML template
│   └── login.html         # Claude OAuth login page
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

The `instructions.txt` file controls how Claude tailors your resume. Edit it through the Settings panel in the app or directly on disk. The default instructions specify:

- Font, sizing, and ATS compliance rules
- Layout and spacing guidelines
- Section ordering and formatting
- Content tailoring strategies (keyword matching, summary rewriting)

### Model Selection

Available models can be selected in the Settings panel:

| Model | Speed | Quality | Best For |
|-------|-------|---------|----------|
| `sonnet` | Fast | High | Quick iterations |
| `opus` | Slower | Highest | Final polished version |

## Troubleshooting

### "Not logged in" error

Visit [http://localhost:5001/login](http://localhost:5001/login) to re-authenticate with your Claude account.

### Port 5001 already in use

```bash
lsof -ti:5001 | xargs kill
```

### Resume doesn't fit on one page

Edit the instructions in Settings to adjust spacing, font size, or content density guidelines.

### Container won't start

```bash
docker compose down
docker compose up --build -d
docker compose logs -f      # Check for errors
```

## License

MIT License. See [LICENSE](LICENSE) for details.
