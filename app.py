import os
import subprocess
import json
import re
import hashlib
import base64
import secrets
from pathlib import Path

import requests as http_requests
from flask import (
    Flask, render_template, request, jsonify, send_file, Response,
    stream_with_context, redirect, session, url_for,
)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", secrets.token_hex(32))

# ── Claude Code OAuth constants ──────────────────────────────────────────────
CLAUDE_CLIENT_ID = "9d1c250a-e61b-44d9-88ed-5944d1962f5e"
CLAUDE_AUTH_URL = "https://claude.ai/oauth/authorize"
CLAUDE_TOKEN_URL = "https://platform.claude.com/v1/oauth/token"
CLAUDE_REDIRECT_URI = "http://localhost:5001/callback"
CLAUDE_PROFILE_URL = "https://api.anthropic.com/api/oauth/profile"
CLAUDE_SCOPES = "org:create_api_key user:profile user:inference user:sessions:claude_code user:mcp_servers user:file_upload"

CLAUDE_CONFIG = Path.home() / ".claude.json"
CLAUDE_CREDENTIALS = Path.home() / ".claude" / ".credentials.json"

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
INSTRUCTIONS_FILE = BASE_DIR / "instructions.txt"
SETTINGS_FILE = BASE_DIR / "settings.json"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

DEFAULT_MODEL = "sonnet"


# ── Claude Code OAuth helpers ────────────────────────────────────────────────

def _generate_pkce():
    """Generate PKCE code_verifier and code_challenge (S256)."""
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b"=").decode()
    return verifier, challenge


def is_claude_authenticated():
    """Check if Claude Code credentials exist and have tokens."""
    if not CLAUDE_CREDENTIALS.exists():
        return False
    try:
        creds = json.loads(CLAUDE_CREDENTIALS.read_text())
        return bool(creds.get("claudeAiOauth", {}).get("accessToken"))
    except Exception:
        return False


def _store_claude_credentials(token_data, profile_data):
    """Write credentials in the format Claude Code expects."""
    # Write tokens to ~/.claude/.credentials.json
    CLAUDE_CREDENTIALS.parent.mkdir(parents=True, exist_ok=True)
    creds = {
        "claudeAiOauth": {
            "accessToken": token_data["access_token"],
            "refreshToken": token_data.get("refresh_token", ""),
            "expiresAt": int(
                (token_data.get("expires_in", 3600) * 1000) +
                __import__("time").time() * 1000
            ),
            "scopes": token_data.get("scope", CLAUDE_SCOPES),
            "subscriptionType": profile_data.get("subscriptionType"),
            "rateLimitTier": profile_data.get("rateLimitTier"),
        }
    }
    CLAUDE_CREDENTIALS.write_text(json.dumps(creds, indent=2))
    os.chmod(str(CLAUDE_CREDENTIALS), 0o600)

    # Update ~/.claude.json with account info
    config = {}
    if CLAUDE_CONFIG.exists():
        try:
            config = json.loads(CLAUDE_CONFIG.read_text())
        except Exception:
            pass

    account = profile_data.get("rawProfile", {})
    config["oauthAccount"] = {
        "accountUuid": account.get("account", {}).get("uuid", ""),
        "emailAddress": account.get("account", {}).get("email_address", ""),
        "organizationUuid": account.get("organization", {}).get("uuid", ""),
        "displayName": account.get("account", {}).get("display_name", ""),
        "hasExtraUsageEnabled": profile_data.get("hasExtraUsageEnabled", False),
        "billingType": profile_data.get("billingType"),
        "accountCreatedAt": account.get("account", {}).get("created_at", ""),
        "subscriptionCreatedAt": account.get("organization", {}).get("created_at", ""),
    }
    CLAUDE_CONFIG.write_text(json.dumps(config, indent=2))


def _fetch_profile(access_token):
    """Fetch profile info from Anthropic API and return structured data."""
    resp = http_requests.get(
        CLAUDE_PROFILE_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        timeout=10,
    )
    resp.raise_for_status()
    raw = resp.json()

    org_type = raw.get("organization", {}).get("organization_type", "")
    sub_map = {
        "claude_max": "max", "claude_pro": "pro",
        "claude_enterprise": "enterprise", "claude_team": "team",
    }

    return {
        "subscriptionType": sub_map.get(org_type),
        "rateLimitTier": raw.get("organization", {}).get("rate_limit_tier"),
        "hasExtraUsageEnabled": raw.get("organization", {}).get("has_extra_usage_enabled", False),
        "billingType": raw.get("organization", {}).get("billing_type"),
        "displayName": raw.get("account", {}).get("display_name"),
        "rawProfile": raw,
    }


def load_settings():
    if SETTINGS_FILE.exists():
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    return {"model": DEFAULT_MODEL}


def save_settings(data):
    SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_template_path():
    for ext in ("tex", "pdf"):
        p = UPLOAD_DIR / f"template.{ext}"
        if p.exists():
            return p
    return None


def get_instructions():
    if INSTRUCTIONS_FILE.exists():
        return INSTRUCTIONS_FILE.read_text(encoding="utf-8")
    return ""


def save_instructions(text: str):
    INSTRUCTIONS_FILE.write_text(text, encoding="utf-8")


PDFLATEX = None
for _candidate in [
    "/Library/TeX/texbin/pdflatex",
    "/usr/local/texlive/2026basic/bin/universal-darwin/pdflatex",
    "/usr/local/bin/pdflatex",
    "/usr/bin/pdflatex",
]:
    if os.path.isfile(_candidate):
        PDFLATEX = _candidate
        break


def compile_tex_to_pdf(tex_path: Path, output_dir: Path) -> Path:
    if PDFLATEX is None:
        raise RuntimeError(
            "pdflatex not found. Install BasicTeX: brew install --cask basictex"
        )
    result = None
    for _ in range(2):
        result = subprocess.run(
            [PDFLATEX, "-interaction=nonstopmode",
             "-output-directory", str(output_dir), str(tex_path)],
            capture_output=True, text=True, timeout=60, cwd=str(output_dir),
        )
    pdf_path = output_dir / (tex_path.stem + ".pdf")
    if not pdf_path.exists():
        # Extract useful error from log
        log_path = output_dir / (tex_path.stem + ".log")
        hint = ""
        if log_path.exists():
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
            for line in log_text.splitlines():
                if "not loadable" in line or "Fatal error" in line:
                    hint += line.strip() + " "
        if "not loadable" in hint:
            hint += "| Fix: sudo /Library/TeX/texbin/tlmgr install helvetic"
        raise RuntimeError(f"pdflatex failed. {hint}".strip())
    return pdf_path


def _extract_latex(text: str) -> str:
    """Extract LaTeX source from Claude's output.

    Handles three cases:
    1. Output wrapped in ```latex ... ``` code fences (with surrounding prose)
    2. Output that starts with \\documentclass (raw LaTeX)
    3. Fallback: strip leading/trailing fences
    """
    # Case 1: extract from code fences anywhere in the text
    m = re.search(r"```(?:latex|tex)\s*\n(.*?)```", text, re.DOTALL)
    if m:
        return m.group(1).strip()

    # Case 2: raw LaTeX — find \documentclass through \end{document}
    m = re.search(r"(\\documentclass.*?\\end\{document\})", text, re.DOTALL)
    if m:
        return m.group(1).strip()

    # Case 3: fallback — strip fences at boundaries
    text = re.sub(r"^```(?:latex|tex)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    return text.strip()


# ── Auth Routes ───────────────────────────────────────────────────────────────


@app.route("/login")
def login_page():
    """Show the login page if not authenticated, otherwise redirect to app."""
    if is_claude_authenticated():
        return redirect("/")
    # Generate PKCE pair and store verifier in session
    verifier, challenge = _generate_pkce()
    state = secrets.token_urlsafe(32)
    session["pkce_verifier"] = verifier
    session["oauth_state"] = state
    auth_url = (
        f"{CLAUDE_AUTH_URL}?client_id={CLAUDE_CLIENT_ID}"
        f"&response_type=code"
        f"&redirect_uri={CLAUDE_REDIRECT_URI}"
        f"&scope={CLAUDE_SCOPES.replace(' ', '+')}"
        f"&code_challenge={challenge}"
        f"&code_challenge_method=S256"
        f"&state={state}"
    )
    return render_template("login.html", auth_url=auth_url)


@app.route("/callback")
def oauth_callback():
    """Handle the OAuth redirect from Claude. The browser arrives here with ?code=...&state=..."""
    code = request.args.get("code", "").strip()
    state = request.args.get("state", "").strip()

    if not code:
        return render_template("login.html", auth_url="/login", error="No authorization code received. Please try again.")

    verifier = session.get("pkce_verifier")
    expected_state = session.get("oauth_state")
    if not verifier:
        return redirect("/login")

    if state != expected_state:
        return redirect("/login")

    # Exchange code for tokens
    try:
        token_resp = http_requests.post(
            CLAUDE_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": CLAUDE_REDIRECT_URI,
                "client_id": CLAUDE_CLIENT_ID,
                "code_verifier": verifier,
                "state": state,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        if token_resp.status_code != 200:
            error_detail = token_resp.text
            app.logger.error(f"Token exchange failed: {token_resp.status_code} {error_detail}")
            return redirect("/login")
        token_data = token_resp.json()
    except Exception as e:
        app.logger.error(f"Token exchange failed: {e}")
        return redirect("/login")

    # Fetch profile info
    try:
        profile = _fetch_profile(token_data["access_token"])
    except Exception as e:
        app.logger.error(f"Profile fetch failed: {e}")
        return redirect("/login")

    # Store credentials where Claude Code expects them
    try:
        _store_claude_credentials(token_data, profile)
    except Exception as e:
        app.logger.error(f"Failed to store credentials: {e}")
        return redirect("/login")

    # Clear session PKCE data
    session.pop("pkce_verifier", None)
    session.pop("oauth_state", None)

    return redirect("/")


@app.route("/api/auth/status")
def auth_status():
    """Check if Claude Code is authenticated."""
    return jsonify({"authenticated": is_claude_authenticated()})


# ── Routes ────────────────────────────────────────────────────────────────────


@app.route("/")
def index():
    if not is_claude_authenticated():
        return redirect("/login")
    return render_template("index.html")


@app.route("/api/status")
def status():
    template = get_template_path()
    settings = load_settings()
    return jsonify({
        "has_template": template is not None,
        "template_name": template.name if template else None,
        "instructions": get_instructions(),
        "model": settings.get("model", DEFAULT_MODEL),
    })


@app.route("/api/upload-template", methods=["POST"])
def upload_template():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400
    ext = Path(file.filename).suffix.lower()
    if ext not in (".tex", ".pdf"):
        return jsonify({"error": "Only .tex and .pdf files are accepted"}), 400
    for old in UPLOAD_DIR.glob("template.*"):
        old.unlink()
    dest = UPLOAD_DIR / f"template{ext}"
    file.save(str(dest))
    return jsonify({"success": True, "template_name": dest.name})


@app.route("/api/update-instructions", methods=["POST"])
def update_instructions():
    data = request.get_json(force=True)
    save_instructions(data.get("instructions", ""))
    return jsonify({"success": True})


@app.route("/api/update-model", methods=["POST"])
def update_model():
    data = request.get_json(force=True)
    model = data.get("model", DEFAULT_MODEL)
    settings = load_settings()
    settings["model"] = model
    save_settings(settings)
    return jsonify({"success": True})


@app.route("/api/generate", methods=["POST"])
def generate():
    """Stream Claude output via SSE, then compile PDF at the end."""
    data = request.get_json(force=True)
    job_description = data.get("job_description", "").strip()
    model = data.get("model", DEFAULT_MODEL)
    if not job_description:
        return jsonify({"error": "Job description is required"}), 400

    template_path = get_template_path()
    if template_path is None:
        return jsonify({"error": "No resume template uploaded yet"}), 400

    # Get tex content — if PDF, we need to convert first (non-streaming)
    if template_path.suffix == ".pdf":
        try:
            result = subprocess.run(
                ["claude", "-p",
                 f"Convert this PDF resume into a clean, compilable LaTeX document. "
                 f"Preserve all content and structure. Output ONLY raw LaTeX code. "
                 f"No markdown fences, no explanation.\n\nPDF file: {template_path}",
                 "--output-format", "text", "--model", model],
                capture_output=True, text=True, timeout=300,
            )
            if result.returncode != 0:
                return jsonify({"error": f"PDF conversion failed: {result.stderr}"}), 500
            tex_content = _extract_latex(result.stdout.strip())
        except Exception as e:
            return jsonify({"error": f"PDF to LaTeX conversion failed: {e}"}), 500
    else:
        tex_content = template_path.read_text(encoding="utf-8")

    instructions = get_instructions()

    # Build prompt with strong output-only framing. The user's instructions
    # may contain "compile / verify" steps — we strip those semantics by
    # wrapping them as *guidelines* and making the output requirement dominant.
    prompt = (
        "CRITICAL: You are a LaTeX resume generator. Your ONLY job is to "
        "output a complete, compilable LaTeX document. Do NOT attempt to "
        "write files, run commands, compile anything, or use any tools. "
        "Do NOT ask for permissions. Do NOT include any prose, markdown, "
        "explanations, or commentary. Your entire response must be ONLY "
        "the raw LaTeX source code starting with \\documentclass and ending "
        "with \\end{document}. Nothing else.\n\n"
        "── TAILORING GUIDELINES ──\n"
        f"{instructions}\n\n"
        "── RESUME TEMPLATE (.tex) ──\n"
        f"{tex_content}\n\n"
        "── JOB DESCRIPTION ──\n"
        f"{job_description}\n\n"
        "Now output the tailored LaTeX resume. Remember: output ONLY the "
        "raw LaTeX code. Start with \\documentclass, end with \\end{document}. "
        "No markdown fences. No explanations. No commentary. Just LaTeX."
    )

    def event_stream():
        # Use --output-format text with Popen for streaming.
        # --max-turns 1 prevents any tool-use attempts.
        proc = subprocess.Popen(
            ["claude", "-p", prompt, "--output-format", "text",
             "--model", model, "--max-turns", "1"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )

        full_text = ""
        chunk_size = 0

        try:
            # Read in small chunks for real-time streaming
            while True:
                chunk = proc.stdout.read(200)
                if not chunk:
                    break
                full_text += chunk
                chunk_size += len(chunk)
                yield f"data: {json.dumps({'type': 'text', 'content': chunk})}\n\n"

            proc.wait()

            if proc.returncode != 0:
                stderr = proc.stderr.read()
                yield f"data: {json.dumps({'type': 'error', 'content': f'Claude exited with code {proc.returncode}: {stderr}'})}\n\n"
                return

            # Extract and save
            tailored_tex = _extract_latex(full_text) if full_text else ""
            if not tailored_tex:
                yield f"data: {json.dumps({'type': 'error', 'content': 'No LaTeX output found in Claude response'})}\n\n"
                return

            for f in OUTPUT_DIR.iterdir():
                f.unlink()

            tex_out = OUTPUT_DIR / "resume.tex"
            tex_out.write_text(tailored_tex, encoding="utf-8")

            has_pdf = False
            pdf_error = ""
            try:
                compile_tex_to_pdf(tex_out, OUTPUT_DIR)
                has_pdf = True
            except Exception as e:
                pdf_error = str(e)

            yield f"data: {json.dumps({'type': 'done', 'has_pdf': has_pdf, 'pdf_error': pdf_error})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
        finally:
            if proc.poll() is None:
                proc.kill()

    return Response(
        stream_with_context(event_stream()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/download/<fmt>")
def download(fmt):
    if fmt not in ("tex", "pdf"):
        return jsonify({"error": "Invalid format"}), 400
    path = OUTPUT_DIR / f"resume.{fmt}"
    if not path.exists():
        return jsonify({"error": "File not found"}), 404
    return send_file(str(path), as_attachment=True, download_name=f"resume.{fmt}")


@app.route("/api/preview")
def preview():
    pdf = OUTPUT_DIR / "resume.pdf"
    if not pdf.exists():
        return jsonify({"error": "No PDF available"}), 404
    return send_file(str(pdf), mimetype="application/pdf")


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, port=5001)
