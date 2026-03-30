document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector(".rank-form");
  const fileInput = document.getElementById("resumes");
  const jobDescriptionInput = document.getElementById("job_description");
  const apiResultsSection = document.getElementById("api-results");
  const apiResultsBody = document.getElementById("api-results-body");
  const downloadLink = document.getElementById("download-report-link");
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
});
