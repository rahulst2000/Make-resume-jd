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
  const downloadTailoredResumeButton = document.getElementById("download-tailored-resume");
  const apiChartsSection = document.getElementById("api-charts");
  const embeddedResults = document.getElementById("ranked-results-data");
  const chartInstances = {};
  let latestTailoredResume = { text: "", filename: "edited_resume.txt" };

  function splitKeywords(value) {
    return (value || "")
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
  }

  function destroyChart(chartKey) {
    if (chartInstances[chartKey]) {
      chartInstances[chartKey].destroy();
      delete chartInstances[chartKey];
    }
  }

  function buildRankingCharts(results, canvasIds) {
    if (!window.Chart || !Array.isArray(results) || !results.length) {
      return;
    }

    const labels = results.map((result) => result.name);
    const scores = results.map((result) => result.score);
    const missingCounts = results.map((result) => splitKeywords(result.missing).length);
    const topResult = results[0];
    const topMatchedCount = splitKeywords(topResult.matched).length;
    const topMissingCount = splitKeywords(topResult.missing).length;
    const scorePalette = [
      "rgba(219, 109, 47, 0.88)",
      "rgba(26, 122, 103, 0.82)",
      "rgba(240, 191, 98, 0.88)",
      "rgba(18, 36, 34, 0.72)",
      "rgba(159, 67, 21, 0.8)",
    ];
    const scoreColors = results.map((_, index) => scorePalette[index % scorePalette.length]);

    destroyChart(canvasIds.score);
    destroyChart(canvasIds.coverage);
    destroyChart(canvasIds.gap);

    const scoreCanvas = document.getElementById(canvasIds.score);
    const coverageCanvas = document.getElementById(canvasIds.coverage);
    const gapCanvas = document.getElementById(canvasIds.gap);

    if (scoreCanvas) {
      chartInstances[canvasIds.score] = new window.Chart(scoreCanvas, {
        type: "bar",
        data: {
          labels,
          datasets: [
            {
              label: "Match Score",
              data: scores,
              borderRadius: 14,
              backgroundColor: scoreColors,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              display: false,
            },
          },
          scales: {
            y: {
              beginAtZero: true,
              max: 100,
              ticks: {
                callback(value) {
                  return `${value}%`;
                },
              },
            },
          },
        },
      });
    }

    if (coverageCanvas) {
      chartInstances[canvasIds.coverage] = new window.Chart(coverageCanvas, {
        type: "doughnut",
        data: {
          labels: ["Matched Keywords", "Missing Keywords"],
          datasets: [
            {
              data: [topMatchedCount, topMissingCount || 0],
              backgroundColor: ["rgba(26, 122, 103, 0.88)", "rgba(219, 109, 47, 0.85)"],
              borderWidth: 0,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: "bottom",
            },
            title: {
              display: true,
              text: `Top resume: ${topResult.name}`,
            },
          },
        },
      });
    }

    if (gapCanvas) {
      chartInstances[canvasIds.gap] = new window.Chart(gapCanvas, {
        type: "line",
        data: {
          labels,
          datasets: [
            {
              label: "Missing Keyword Count",
              data: missingCounts,
              borderColor: "rgba(159, 67, 21, 0.95)",
              backgroundColor: "rgba(219, 109, 47, 0.18)",
              fill: true,
              tension: 0.32,
              pointRadius: 4,
              pointBackgroundColor: "rgba(159, 67, 21, 0.95)",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              display: false,
            },
          },
          scales: {
            y: {
              beginAtZero: true,
              ticks: {
                precision: 0,
              },
            },
          },
        },
      });
    }
  }

  if (embeddedResults) {
    const serverResults = JSON.parse(embeddedResults.textContent || "[]");
    buildRankingCharts(serverResults, {
      score: "results-score-chart",
      coverage: "results-coverage-chart",
      gap: "results-gap-chart",
    });
  }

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

      buildRankingCharts(payload.results, {
        score: "api-score-chart",
        coverage: "api-coverage-chart",
        gap: "api-gap-chart",
      });

      downloadLink.href = payload.download_url;
      if (apiChartsSection) {
        apiChartsSection.hidden = false;
      }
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

  function buildTailoredFilename(result, mode) {
    const sourceName = (result.source_resume_name || "resume").replace(/\.[^.]+$/, "");
    const safeBase = sourceName
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "") || "resume";
    return `${safeBase}_${mode}_edited.txt`;
  }

  if (downloadTailoredResumeButton) {
    downloadTailoredResumeButton.addEventListener("click", () => {
      if (!latestTailoredResume.text.trim()) {
        window.alert("Generate an edited resume first.");
        return;
      }

      const blob = new Blob([latestTailoredResume.text], { type: "text/plain;charset=utf-8" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = latestTailoredResume.filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    });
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
      latestTailoredResume = {
        text: result.tailored_resume,
        filename: buildTailoredFilename(result, mode),
      };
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
