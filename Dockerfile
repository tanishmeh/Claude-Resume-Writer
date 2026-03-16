FROM python:3.12-slim

# Install system dependencies: TeX Live for pdflatex, Node.js for Claude CLI
RUN apt-get update && apt-get install -y --no-install-recommends \
    texlive-latex-base \
    texlive-fonts-recommended \
    texlive-fonts-extra \
    texlive-latex-extra \
    curl \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && npm install -g @anthropic-ai/claude-code \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create runtime directories
RUN mkdir -p uploads output /root/.claude

# Initialize .claude.json so Claude CLI doesn't complain about missing config
RUN echo '{}' > /root/.claude.json

EXPOSE 5001

CMD ["python", "app.py"]
