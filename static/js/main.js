document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector(".rank-form");
  const tailorForm = document.querySelector(".tailor-form");
  const fileInput = document.getElementById("resumes");
  const jobDescriptionInput = document.getElementById("job_description");
  const apiResultsSection = document.getElementById("api-results");
  const apiResultsBody = document.getElementById("api-results-body");
  const downloadLink = document.getElementById("download-report-link");
  const tailorResultsSection = document.getElementById("tailor-results");
  const tailorModeLabel = document.getElementById("tailor-mode-label");
  const tailorModeBadge = document.getElementById("tailor-mode-badge");
  const priorityKeywords = document.getElementById("priority-keywords");
  const matchedKeywords = document.getElementById("matched-keywords");
  const missingKeywords = document.getElementById("missing-keywords");
  const highlightList = document.getElementById("highlight-list");
  const editingNotes = document.getElementById("editing-notes");
  const tailoredResumeOutput = document.getElementById("tailored_resume_output");
  if (!fileInput) {
    return;
  }

  fileInput.addEventListener("change", () => {
    const tooManyFiles = fileInput.files.length > 20;
    if (tooManyFiles) {
      fileInput.setCustomValidity("Please upload no more than 20 resumes at a time.");
    } else {
      fileInput.setCustomValidity("");
    }
  });

  if (!form || !jobDescriptionInput || !apiResultsSection || !apiResultsBody || !downloadLink) {
    return;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (!form.reportValidity()) {
      return;
    }

    const formData = new FormData(form);
    const submitButton = form.querySelector("button[type='submit']");
    const originalLabel = submitButton.textContent;
    submitButton.disabled = true;
    submitButton.textContent = "Ranking...";

    try {
      const response = await fetch(form.dataset.apiUrl, {
        method: "POST",
        body: formData,
        headers: {
          Accept: "application/json",
        },
      });

      const payload = await response.json();
      if (!response.ok || !payload.ok) {
        throw new Error(payload.error || "Unable to rank resumes right now.");
      }

      apiResultsBody.innerHTML = payload.results
        .map(
          (result) => `
            <tr>
              <td>${result.rank}</td>
              <td>${result.name}</td>
              <td><span class="score-pill">${result.score}%</span></td>
              <td class="matched">${result.matched || "No direct overlap detected"}</td>
              <td class="missing">${result.missing || "No major gaps detected"}</td>
            </tr>
          `
        )
        .join("");

      downloadLink.href = payload.download_url;
      apiResultsSection.hidden = false;
      apiResultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      window.alert(error.message);
    } finally {
      submitButton.disabled = false;
      submitButton.textContent = originalLabel;
    }
  });

  if (!tailorForm) {
    return;
  }

  tailorForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const submitter = event.submitter;
    const mode = submitter?.value || "ai";
    if (!tailorForm.reportValidity()) {
      return;
    }

    const formData = new FormData(tailorForm);
    formData.set("mode", mode);

    const aiButton = tailorForm.querySelector("button[value='ai']");
    const manualButton = tailorForm.querySelector("button[value='manual']");
    aiButton.disabled = true;
    manualButton.disabled = true;

    const originalAiLabel = aiButton.textContent;
    const originalManualLabel = manualButton.textContent;
    submitter.textContent = mode === "ai" ? "Generating AI Draft..." : "Building Manual Template...";

    try {
      const response = await fetch(tailorForm.dataset.apiUrl, {
        method: "POST",
        body: formData,
        headers: {
          Accept: "application/json",
        },
      });

      const payload = await response.json();
      if (!response.ok || !payload.ok) {
        throw new Error(payload.error || "Unable to tailor the resume right now.");
      }

      const result = payload.result;
      tailorModeLabel.textContent = result.mode_label;
      tailorModeBadge.textContent = result.mode === "manual" ? "Manual" : "AI";
      priorityKeywords.textContent = result.priority_keywords.join(", ") || "No keywords detected";
      matchedKeywords.textContent = result.matched_keywords.join(", ") || "No strong overlap yet";
      missingKeywords.textContent = result.missing_keywords.join(", ") || "No major keyword gaps";
      highlightList.innerHTML = result.reordered_highlights
        .map((item) => `<li>${item}</li>`)
        .join("");
      editingNotes.innerHTML = result.editing_notes
        .map((item) => `<li>${item}</li>`)
        .join("");
      tailoredResumeOutput.value = result.tailored_resume;
      tailorResultsSection.hidden = false;
      tailorResultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      window.alert(error.message);
    } finally {
      aiButton.disabled = false;
      manualButton.disabled = false;
      aiButton.textContent = originalAiLabel;
      manualButton.textContent = originalManualLabel;
    }
  });
});
