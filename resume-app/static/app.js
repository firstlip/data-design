/* ── Toggle paste/URL panels ── */
document.querySelectorAll(".toggle-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".toggle-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".input-panel").forEach((p) => p.classList.add("hidden"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.target).classList.remove("hidden");
  });
});

/* ── Build form: loading state + AJAX error handling ── */
const buildForm = document.getElementById("build-form");
if (buildForm) {
  buildForm.addEventListener("submit", (e) => {
    const btn = document.getElementById("submit-btn");
    const label = btn.querySelector(".btn-label");
    const loading = btn.querySelector(".btn-loading");
    label.classList.add("hidden");
    loading.classList.remove("hidden");
    btn.disabled = true;
    document.getElementById("error-box")?.classList.add("hidden");
  });
}

/* ── Review page: Save to bank ── */
const saveBankBtn = document.getElementById("save-bank-btn");
if (saveBankBtn) {
  saveBankBtn.addEventListener("click", async () => {
    const html = document.getElementById("resume-content").innerHTML;
    document.getElementById("save-html-input").value = html;

    saveBankBtn.disabled = true;
    saveBankBtn.textContent = "Saving…";

    const form = document.getElementById("save-form");
    const data = new FormData(form);

    try {
      const resp = await fetch("/save", { method: "POST", body: data });
      const json = await resp.json();
      if (json.success) {
        showStatus("Saved to bank ✓", "success");
        saveBankBtn.textContent = "Saved ✓";
      } else {
        showStatus(json.error || "Save failed", "error");
        saveBankBtn.textContent = "Save to bank";
        saveBankBtn.disabled = false;
      }
    } catch {
      showStatus("Network error — try again", "error");
      saveBankBtn.textContent = "Save to bank";
      saveBankBtn.disabled = false;
    }
  });
}

/* ── Review page: Save to Drive ── */
const saveDriveBtn = document.getElementById("save-drive-btn");
if (saveDriveBtn) {
  saveDriveBtn.addEventListener("click", async () => {
    const html = document.getElementById("resume-content").innerHTML;
    document.getElementById("drive-html-input").value = html;

    saveDriveBtn.disabled = true;
    saveDriveBtn.textContent = "Uploading…";

    const form = document.getElementById("drive-form");
    const data = new FormData(form);

    try {
      const resp = await fetch("/save-to-drive", { method: "POST", body: data });
      const json = await resp.json();
      if (json.success) {
        showStatus("Saved to Google Drive ✓", "success");
        saveDriveBtn.textContent = "Open in Drive →";
        saveDriveBtn.disabled = false;
        saveDriveBtn.onclick = () => window.open(json.url, "_blank");
      } else {
        showStatus(json.error || "Upload failed", "error");
        saveDriveBtn.textContent = "Save to Drive";
        saveDriveBtn.disabled = false;
      }
    } catch {
      showStatus("Network error — try again", "error");
      saveDriveBtn.textContent = "Save to Drive";
      saveDriveBtn.disabled = false;
    }
  });
}

/* ── Status bar helper ── */
function showStatus(msg, type) {
  const bar = document.getElementById("status-bar");
  if (!bar) return;
  bar.textContent = msg;
  bar.className = `status-bar ${type}`;
  setTimeout(() => bar.classList.add("hidden"), 4000);
}
