document.addEventListener("DOMContentLoaded", () => {
  const fileInput = document.getElementById("resumes");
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
});
