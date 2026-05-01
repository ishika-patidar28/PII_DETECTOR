document.addEventListener("DOMContentLoaded", () => {
    const tabs = document.querySelectorAll(".tab-btn");
    const tabContents = document.querySelectorAll(".tab-content");
    const uploadArea = document.getElementById("uploadArea");
    const fileInput = document.getElementById("fileInput");
    const fileInfo = document.getElementById("fileInfo");
    const fileNameDisplay = document.getElementById("fileName");
    const scanBtn = document.getElementById("scanBtn");
    const analyzeBtn = document.getElementById("analyzeBtn");
    const manualText = document.getElementById("manualText");
    const loading = document.getElementById("loading");
    const errorContainer = document.getElementById("errorContainer");
    const errorText = document.getElementById("errorText");
    const closeErrorBtn = document.getElementById("closeErrorBtn");
    const resultsSection = document.getElementById("resultsSection");
    const resultsIntro = document.getElementById("resultsIntro");
    const piiCount = document.getElementById("piiCount");
    const categoryCount = document.getElementById("categoryCount");
    const reviewStatus = document.getElementById("reviewStatus");
    const piiResults = document.getElementById("piiResults");
    const documentSignals = document.getElementById("documentSignals");
    const extractedText = document.getElementById("extractedText");
    const redactedText = document.getElementById("redactedText");
    const copyRedactedBtn = document.getElementById("copyRedactedBtn");
    const downloadRedactedBtn = document.getElementById("downloadRedactedBtn");
    const newScanBtn = document.getElementById("newScanBtn");
    const visualRedactionCard = document.getElementById("visualRedactionCard");
    const visualPreviewImage = document.getElementById("visualPreviewImage");
    const visualPreviewFallback = document.getElementById("visualPreviewFallback");
    const downloadMaskedDocBtn = document.getElementById("downloadMaskedDocBtn");

    let latestRedactedText = "";

    tabs.forEach((button) => {
        button.addEventListener("click", () => {
            tabs.forEach((tab) => tab.classList.remove("active"));
            tabContents.forEach((content) => content.classList.remove("active"));

            button.classList.add("active");
            document.getElementById(button.dataset.tab).classList.add("active");
        });
    });

    uploadArea.addEventListener("click", () => fileInput.click());
    uploadArea.addEventListener("dragover", (event) => {
        event.preventDefault();
        uploadArea.classList.add("drag-over");
    });
    uploadArea.addEventListener("dragleave", () => uploadArea.classList.remove("drag-over"));
    uploadArea.addEventListener("drop", (event) => {
        event.preventDefault();
        uploadArea.classList.remove("drag-over");
        const [file] = event.dataTransfer.files;
        setSelectedFile(file);
    });
    fileInput.addEventListener("change", () => setSelectedFile(fileInput.files[0]));

    scanBtn.addEventListener("click", async () => {
        const file = fileInput.files[0];
        if (!file) {
            showError("Choose a file before scanning.");
            return;
        }

        const formData = new FormData();
        formData.append("file", file);
        await submitRequest("/api/detect_pii", { method: "POST", body: formData });
    });

    analyzeBtn.addEventListener("click", async () => {
        const text = manualText.value.trim();
        if (!text) {
            showError("Paste some text before running analysis.");
            return;
        }

        await submitRequest("/api/analyze-text", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text }),
        });
    });

    copyRedactedBtn.addEventListener("click", async () => {
        if (!latestRedactedText) {
            return;
        }

        await navigator.clipboard.writeText(latestRedactedText);
        copyRedactedBtn.textContent = "Copied";
        window.setTimeout(() => {
            copyRedactedBtn.textContent = "Copy";
        }, 1500);
    });

    downloadRedactedBtn.addEventListener("click", () => {
        if (!latestRedactedText) {
            return;
        }

        const blob = new Blob([latestRedactedText], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "redacted-output.txt";
        link.click();
        URL.revokeObjectURL(url);
    });

    newScanBtn.addEventListener("click", resetState);
    closeErrorBtn.addEventListener("click", () => errorContainer.hidden = true);

    function setSelectedFile(file) {
        if (!file) {
            return;
        }

        const transfer = new DataTransfer();
        transfer.items.add(file);
        fileInput.files = transfer.files;
        fileNameDisplay.textContent = file.name;
        fileInfo.hidden = false;
    }

    async function submitRequest(url, options) {
        hideError();
        setLoading(true);

        try {
            const response = await fetch(url, options);
            const contentType = response.headers.get("content-type") || "";
            const data = contentType.includes("application/json")
                ? await response.json()
                : { error: await response.text() };

            if (!response.ok) {
                throw new Error(formatError(data.error || "Unable to complete analysis."));
            }

            if (!contentType.includes("application/json")) {
                throw new Error("The server returned an unexpected response. Please reload the page and try again.");
            }

            renderResults(data);
        } catch (error) {
            showError(error.message);
        } finally {
            setLoading(false);
        }
    }

    function renderResults(data) {
        piiCount.textContent = data.pii_count;
        categoryCount.textContent = data.category_count;
        reviewStatus.textContent = data.needs_review ? "Review Required" : "Clear";
        latestRedactedText = data.redacted_text || "";
        extractedText.textContent = data.safe_preview || data.redacted_text || "";
        redactedText.textContent = latestRedactedText;
        resultsIntro.hidden = true;

        piiResults.innerHTML = "";
        if (data.findings && data.findings.length) {
            piiResults.className = "stack-list";
            data.findings.forEach((finding) => {
                const item = document.createElement("article");
                item.className = "finding-item";
                item.innerHTML = `
                    <strong>${finding.type}</strong>
                    <span>${finding.masked_value}</span>
                    <small>${finding.category} | risk ${finding.risk}</small>
                `;
                piiResults.appendChild(item);
            });
        } else {
            piiResults.className = "stack-list empty-state";
            piiResults.textContent = "No findings detected.";
        }

        documentSignals.innerHTML = "";
        if (data.document_signals && data.document_signals.length) {
            documentSignals.className = "stack-list";
            data.document_signals.forEach((signal) => {
                const item = document.createElement("article");
                item.className = "signal-item";
                item.innerHTML = `
                    <strong>${signal.document_type}</strong>
                    <small>confidence score ${signal.confidence}</small>
                `;
                documentSignals.appendChild(item);
            });
        } else {
            documentSignals.className = "stack-list empty-state";
            documentSignals.textContent = "No document signatures detected.";
        }

        if (data.redacted_file_url) {
            visualRedactionCard.hidden = false;
            downloadMaskedDocBtn.href = data.redacted_file_url;
            downloadMaskedDocBtn.setAttribute("download", data.redacted_file_name || "masked-document");

            if (data.redacted_file_kind === "image") {
                visualPreviewImage.hidden = false;
                visualPreviewImage.src = `${data.redacted_file_url}?t=${Date.now()}`;
                visualPreviewFallback.hidden = true;
            } else {
                visualPreviewImage.hidden = true;
                visualPreviewImage.removeAttribute("src");
                visualPreviewFallback.hidden = false;
                visualPreviewFallback.textContent = "Masked PDF created. Use the download button to open the redacted document.";
            }
        } else {
            visualRedactionCard.hidden = true;
            visualPreviewImage.hidden = true;
            visualPreviewImage.removeAttribute("src");
            visualPreviewFallback.hidden = false;
            downloadMaskedDocBtn.removeAttribute("href");
        }

        resultsSection.classList.add("has-results");
    }

    function resetState() {
        fileInfo.hidden = true;
        fileInput.value = "";
        manualText.value = "";
        latestRedactedText = "";
        piiCount.textContent = "0";
        categoryCount.textContent = "0";
        reviewStatus.textContent = "Clear";
        piiResults.className = "stack-list empty-state";
        piiResults.textContent = "No findings yet.";
        documentSignals.className = "stack-list empty-state";
        documentSignals.textContent = "No document signatures detected.";
        extractedText.textContent = "";
        redactedText.textContent = "";
        visualRedactionCard.hidden = true;
        visualPreviewImage.hidden = true;
        visualPreviewImage.removeAttribute("src");
        visualPreviewFallback.hidden = false;
        visualPreviewFallback.textContent = "A downloadable masked document will appear here after image or PDF redaction is created.";
        downloadMaskedDocBtn.removeAttribute("href");
        resultsIntro.hidden = false;
        resultsSection.classList.remove("has-results");
        hideError();
    }

    function setLoading(isLoading) {
        loading.hidden = !isLoading;
    }

    function showError(message) {
        errorText.textContent = message;
        errorContainer.hidden = false;
    }

    function hideError() {
        errorContainer.hidden = true;
        errorText.textContent = "";
    }

    function formatError(message) {
        if (!message) {
            return "Unable to complete analysis.";
        }

        if (message.includes("<!doctype") || message.includes("<html")) {
            return "The server returned an unexpected page instead of scan data. Restart the Flask app and try again.";
        }

        return message;
    }
});
