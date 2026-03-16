(() => {
    "use strict";

    // ── DOM refs ────────────────────────────────────────────────────────────
    const $onboarding        = document.getElementById("onboarding");
    const $onboardingFile    = document.getElementById("onboarding-file");
    const $onboardingUpload  = document.getElementById("onboarding-upload-area");
    const $onboardingStatus  = document.getElementById("onboarding-status");

    const $app               = document.getElementById("app");

    const $settingsPanel     = document.getElementById("settings-panel");
    const $settingsBackdrop  = document.getElementById("settings-backdrop");
    const $settingsOpen      = document.getElementById("settings-open");
    const $settingsClose     = document.getElementById("settings-close");
    const $settingsFile      = document.getElementById("settings-file");
    const $settingsUploadSt  = document.getElementById("settings-upload-status");
    const $templateName      = document.getElementById("current-template-name");
    const $modelSelect       = document.getElementById("model-select");
    const $modelStatus       = document.getElementById("model-status");
    const $instructionsInput = document.getElementById("instructions-input");
    const $saveInstructions  = document.getElementById("save-instructions");
    const $instructionsSt    = document.getElementById("instructions-status");

    const $jobDescription    = document.getElementById("job-description");
    const $generateBtn       = document.getElementById("generate-btn");
    const $clearBtn          = document.getElementById("clear-btn");
    const $generateStatus    = document.getElementById("generate-status");
    const $previewArea       = document.getElementById("preview-area");
    const $previewPlaceholder = document.getElementById("preview-placeholder");
    const $downloadBtns      = document.getElementById("download-btns");

    const $outputBox         = document.getElementById("output-box");
    const $outputLog         = document.getElementById("output-log");
    const $outputSpinner     = document.getElementById("output-spinner");
    const $outputBoxLabel    = document.getElementById("output-box-label");

    const $darkModeToggle    = document.getElementById("dark-mode-toggle");
    const $iconSun           = document.getElementById("icon-sun");
    const $iconMoon          = document.getElementById("icon-moon");

    // ── Helpers ─────────────────────────────────────────────────────────────
    function showStatus(el, msg, type = "info") {
        el.textContent = msg;
        el.className = `status-msg ${type}`;
        el.classList.remove("hidden");
    }
    function hideStatus(el) { el.classList.add("hidden"); }

    async function api(url, opts = {}) {
        const res = await fetch(url, opts);
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Request failed");
        return data;
    }

    // ── Auto-resize textarea ────────────────────────────────────────────────
    function autoResize(el) {
        el.style.height = "auto";
        el.style.height = el.scrollHeight + "px";
    }
    $instructionsInput.addEventListener("input", () => autoResize($instructionsInput));

    // ── Dark mode ───────────────────────────────────────────────────────────
    function setDarkMode(on) {
        document.documentElement.setAttribute("data-theme", on ? "dark" : "light");
        $iconSun.classList.toggle("hidden", !on);
        $iconMoon.classList.toggle("hidden", on);
        localStorage.setItem("theme", on ? "dark" : "light");
    }

    // Init from localStorage
    const savedTheme = localStorage.getItem("theme");
    if (savedTheme === "dark") setDarkMode(true);

    $darkModeToggle.addEventListener("click", () => {
        const isDark = document.documentElement.getAttribute("data-theme") === "dark";
        setDarkMode(!isDark);
    });

    // ── Init: check status ──────────────────────────────────────────────────
    async function init() {
        try {
            const data = await api("/api/status");
            if (data.has_template) {
                showApp(data);
            } else {
                $onboarding.classList.remove("hidden");
            }
        } catch (e) {
            $onboarding.classList.remove("hidden");
        }
    }

    function showApp(data) {
        $onboarding.classList.add("hidden");
        $app.classList.remove("hidden");
        if (data.template_name) {
            $templateName.textContent = `Current: ${data.template_name}`;
        }
        if (data.instructions != null) {
            $instructionsInput.value = data.instructions;
            requestAnimationFrame(() => autoResize($instructionsInput));
        }
        if (data.model) {
            $modelSelect.value = data.model;
        }
    }

    // ── Onboarding upload ───────────────────────────────────────────────────
    $onboardingFile.addEventListener("change", async () => {
        const file = $onboardingFile.files[0];
        if (!file) return;
        await uploadTemplate(file, $onboardingStatus, () => {
            api("/api/status").then(showApp);
        });
    });

    $onboardingUpload.addEventListener("dragover", e => { e.preventDefault(); $onboardingUpload.style.borderColor = "var(--primary)"; });
    $onboardingUpload.addEventListener("dragleave", () => { $onboardingUpload.style.borderColor = ""; });
    $onboardingUpload.addEventListener("drop", async e => {
        e.preventDefault();
        $onboardingUpload.style.borderColor = "";
        const file = e.dataTransfer.files[0];
        if (!file) return;
        await uploadTemplate(file, $onboardingStatus, () => {
            api("/api/status").then(showApp);
        });
    });

    // ── Settings panel ──────────────────────────────────────────────────────
    function openSettings() {
        $settingsPanel.classList.remove("hidden");
        $settingsBackdrop.classList.remove("hidden");
        requestAnimationFrame(() => {
            $settingsPanel.classList.add("open");
            autoResize($instructionsInput);
        });
    }
    function closeSettings() {
        $settingsPanel.classList.remove("open");
        $settingsBackdrop.classList.add("hidden");
        setTimeout(() => $settingsPanel.classList.add("hidden"), 300);
    }
    $settingsOpen.addEventListener("click", openSettings);
    $settingsClose.addEventListener("click", closeSettings);
    $settingsBackdrop.addEventListener("click", closeSettings);

    // ── Settings: upload new template ───────────────────────────────────────
    $settingsFile.addEventListener("change", async () => {
        const file = $settingsFile.files[0];
        if (!file) return;
        await uploadTemplate(file, $settingsUploadSt, () => {
            $templateName.textContent = `Current: template${file.name.substring(file.name.lastIndexOf("."))}`;
        });
    });

    async function uploadTemplate(file, statusEl, onSuccess) {
        hideStatus(statusEl);
        const ext = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();
        if (ext !== ".tex" && ext !== ".pdf") {
            showStatus(statusEl, "Only .tex and .pdf files are accepted.", "error");
            return;
        }
        showStatus(statusEl, "Uploading...", "info");
        const fd = new FormData();
        fd.append("file", file);
        try {
            await api("/api/upload-template", { method: "POST", body: fd });
            showStatus(statusEl, "Template uploaded successfully!", "success");
            if (onSuccess) onSuccess();
        } catch (e) {
            showStatus(statusEl, e.message, "error");
        }
    }

    // ── Settings: save model ────────────────────────────────────────────────
    $modelSelect.addEventListener("change", async () => {
        try {
            await api("/api/update-model", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ model: $modelSelect.value }),
            });
            showStatus($modelStatus, "Model updated!", "success");
            setTimeout(() => hideStatus($modelStatus), 2000);
        } catch (e) {
            showStatus($modelStatus, e.message, "error");
        }
    });

    // ── Settings: save instructions ─────────────────────────────────────────
    $saveInstructions.addEventListener("click", async () => {
        hideStatus($instructionsSt);
        try {
            await api("/api/update-instructions", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ instructions: $instructionsInput.value }),
            });
            showStatus($instructionsSt, "Instructions saved!", "success");
            setTimeout(() => hideStatus($instructionsSt), 2000);
        } catch (e) {
            showStatus($instructionsSt, e.message, "error");
        }
    });

    // ── Generate (streaming) ────────────────────────────────────────────────
    let abortController = null;

    $generateBtn.addEventListener("click", async () => {
        const jd = $jobDescription.value.trim();
        if (!jd) {
            showStatus($generateStatus, "Please paste a job description first.", "error");
            return;
        }
        hideStatus($generateStatus);
        enterGeneratingState();

        abortController = new AbortController();

        try {
            const res = await fetch("/api/generate", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ job_description: jd, model: $modelSelect.value }),
                signal: abortController.signal,
            });

            if (!res.ok) {
                const err = await res.json();
                throw new Error(err.error || "Request failed");
            }

            const reader = res.body.getReader();
            const decoder = new TextDecoder();
            let buffer = "";

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split("\n");
                buffer = lines.pop(); // keep incomplete line

                for (const line of lines) {
                    if (!line.startsWith("data: ")) continue;
                    const jsonStr = line.slice(6).trim();
                    if (!jsonStr) continue;

                    let event;
                    try { event = JSON.parse(jsonStr); } catch { continue; }

                    handleStreamEvent(event);
                }
            }
        } catch (e) {
            if (e.name !== "AbortError") {
                showStatus($generateStatus, e.message, "error");
            }
            exitGeneratingState(false);
            return;
        }
    });

    function handleStreamEvent(event) {
        switch (event.type) {
            case "thinking":
                appendToLog(event.content, "thinking-text");
                break;
            case "text":
                appendToLog(event.content, "");
                break;
            case "result":
                if (event.content) {
                    appendToLog("\n" + event.content, "result-text");
                }
                break;
            case "done":
                exitGeneratingState(true);
                if (event.has_pdf) {
                    renderPdfPreview();
                    $downloadBtns.classList.remove("hidden");
                    document.getElementById("dl-pdf").classList.remove("hidden");
                } else {
                    $downloadBtns.classList.remove("hidden");
                    document.getElementById("dl-pdf").classList.add("hidden");
                    if (event.pdf_error) {
                        showStatus($generateStatus,
                            `Resume generated (.tex only). PDF issue: ${event.pdf_error}`, "info");
                    }
                }
                break;
            case "error":
                appendToLog("\nError: " + event.content, "result-text");
                exitGeneratingState(false);
                showStatus($generateStatus, event.content, "error");
                break;
        }
    }

    function appendToLog(text, className) {
        if (!text) return;
        const span = document.createElement("span");
        if (className) span.className = className;
        span.textContent = text;
        $outputLog.appendChild(span);
        $outputLog.scrollTop = $outputLog.scrollHeight;
    }

    function enterGeneratingState() {
        // Shrink job description
        $jobDescription.classList.add("shrunk");

        // Show output box with animation
        $outputLog.innerHTML = "";
        $outputBox.classList.add("visible");
        $outputSpinner.style.display = "";
        $outputBoxLabel.textContent = "Claude is generating...";

        // Button states
        setGenerating(true);
        $clearBtn.classList.add("hidden");

        // Reset preview
        $previewArea.innerHTML = "";
        $previewArea.appendChild($previewPlaceholder);
        $previewPlaceholder.classList.remove("hidden");
        $downloadBtns.classList.add("hidden");
    }

    function exitGeneratingState(success) {
        $outputSpinner.style.display = "none";
        $outputBoxLabel.textContent = success ? "Done" : "Stopped";
        setGenerating(false);
        $clearBtn.classList.remove("hidden");
    }

    // ── Clear button ────────────────────────────────────────────────────────
    $clearBtn.addEventListener("click", () => {
        // Abort if still running
        if (abortController) {
            abortController.abort();
            abortController = null;
        }

        // Restore job description to full size
        $jobDescription.classList.remove("shrunk");

        // Hide output box
        $outputBox.classList.remove("visible");

        // Reset preview
        $previewArea.innerHTML = "";
        $previewArea.appendChild($previewPlaceholder);
        $previewPlaceholder.classList.remove("hidden");
        $downloadBtns.classList.add("hidden");

        // Hide clear button
        $clearBtn.classList.add("hidden");

        // Hide status
        hideStatus($generateStatus);
    });

    function setGenerating(on) {
        $generateBtn.disabled = on;
        $generateBtn.querySelector(".btn-label").classList.toggle("hidden", on);
        $generateBtn.querySelector(".btn-spinner").classList.toggle("hidden", !on);
    }

    function renderPdfPreview() {
        $previewPlaceholder.classList.add("hidden");
        const iframe = document.createElement("iframe");
        iframe.src = `/api/preview?t=${Date.now()}`;
        iframe.title = "Resume Preview";
        // Remove placeholder, add iframe
        $previewArea.innerHTML = "";
        $previewArea.appendChild(iframe);
    }

    // ── Boot ────────────────────────────────────────────────────────────────
    init();
})();
