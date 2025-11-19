// Point this to your running backend
const API_BASE = "http://127.0.0.1:8011";

document.addEventListener("DOMContentLoaded", () => {
  // Inputs
  const resumeText = document.getElementById("resumeText");
  const jobText    = document.getElementById("jobText");
  const resumeFile = document.getElementById("resumeFile");
  const jobFile    = document.getElementById("jobFile");

  const nameEl = document.getElementById("name");
  const roleEl = document.getElementById("role");
  const compEl = document.getElementById("company");

  // Tone
  const toneEl = document.getElementById("tone");

  // Outputs
  const outEl    = document.getElementById("out");
  const letterEl = document.getElementById("letter");

  // Buttons & spinner
  const btnMatch = document.getElementById("btnMatch");
  const btnCover = document.getElementById("btnCover");
  const spinner  = document.getElementById("spinner");

  // Letter actions
  const btnCopy  = document.getElementById("btnCopy");
  const btnDoc   = document.getElementById("btnDoc");
  const btnPdf   = document.getElementById("btnPdf");
  const printFrame = document.getElementById("printFrame");

  // Tabs
  const tabs = Array.from(document.querySelectorAll(".tab"));
  const panels = Array.from(document.querySelectorAll(".tab-panel"));

  const showJSON = (obj) => {
    if (!outEl) return;
    outEl.textContent = typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
  };
  const showLetter = (text) => {
    if (!letterEl) return;
    letterEl.textContent = text || "(your cover letter will appear here)";
  };
  const busy = (b) => {
    if (btnMatch) btnMatch.disabled = b;
    if (btnCover) btnCover.disabled = b;
    if (btnCopy)  btnCopy.disabled  = b;
    if (btnDoc)   btnDoc.disabled   = b;
    if (btnPdf)   btnPdf.disabled   = b;
    if (spinner) spinner.classList.toggle("hidden", !b);
  };

  // -------------------- MATCH HELPERS --------------------
  async function callMatchWithText() {
    const payload = {
      resume_text: (resumeText?.value || "").trim(),
      job_text:    (jobText?.value || "").trim(),
    };
    if (!payload.resume_text || !payload.job_text) {
      throw new Error("Please paste both Resume and Job Description (or upload files).");
    }
    const res = await fetch(`${API_BASE}/match`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
    return res.json();
  }

  async function callMatchWithFiles() {
    const f1 = resumeFile?.files?.[0];
    const f2 = jobFile?.files?.[0];
    if (!f1 || !f2) throw new Error("Please upload BOTH files to use file matching.");
    const form = new FormData();
    form.append("resume", f1);
    form.append("job", f2);
    const res = await fetch(`${API_BASE}/match-file`, { method: "POST", body: form });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
    return res.json();
  }

  async function runMatch() {
    const useFiles = (resumeFile?.files?.length && jobFile?.files?.length);
    return useFiles ? callMatchWithFiles() : callMatchWithText();
  }

  // -------------------- COVER LETTER HELPERS --------------------
  // JSON route when using pasted text
  async function callCoverLetterJSON() {
    const payload = {
      candidate_name: (nameEl?.value || "").trim(),
      role:           (roleEl?.value || "").trim(),
      company:        (compEl?.value || "").trim(),
      resume_text:    (resumeText?.value || "").trim(),
      job_text:       (jobText?.value || "").trim(),
      tone:           (toneEl?.value || "formal"), // backend may ignore; we do client-side touch-up
    };

    if (!payload.resume_text || !payload.job_text) {
      throw new Error("For cover letters, paste Resume and Job Description text (or upload files instead).");
    }
    if (!payload.candidate_name || !payload.role || !payload.company) {
      throw new Error("Fill Name, Role and Company to generate the cover letter.");
    }

    const res = await fetch(`${API_BASE}/cover-letter`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
    return res.json();
  }

  // Multipart route when using uploaded files
  async function callCoverLetterFiles() {
    const f1 = resumeFile?.files?.[0];
    const f2 = jobFile?.files?.[0];
    if (!f1 || !f2) {
      throw new Error("Please upload BOTH Resume and Job Description files for file-based cover letter.");
    }

    const candidate_name = (nameEl?.value || "").trim();
    const role           = (roleEl?.value || "").trim();
    const company        = (compEl?.value || "").trim();
    if (!candidate_name || !role || !company) {
      throw new Error("Fill Name, Role and Company to generate the cover letter.");
    }

    const form = new FormData();
    form.append("resume", f1);
    form.append("job", f2);
    form.append("candidate_name", candidate_name);
    form.append("role", role);
    form.append("company", company);
    // tone isn't supported by the backend endpoint; we’ll still apply client-side tone below

    const res = await fetch(`${API_BASE}/cover-letter-file`, { method: "POST", body: form });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
    return res.json();
  }

  // Decide which cover letter route to use
  async function runCoverLetter() {
    const useFiles = (resumeFile?.files?.length && jobFile?.files?.length);
    return useFiles ? callCoverLetterFiles() : callCoverLetterJSON();
  }

  // -------------------- UI WIRES --------------------
  btnMatch?.addEventListener("click", async () => {
    busy(true);
    activateTab("tab-match");
    try {
      const data = await runMatch();
      showJSON({
        similarity: data.similarity,
        matched_skills: data.matched_skills,
        missing_skills: data.missing_skills,
        resume_keywords: data.resume_keywords,
        job_keywords: data.job_keywords,
      });
    } catch (e) {
      showJSON(`Error: ${e.message}`);
    } finally {
      busy(false);
    }
  });

  btnCover?.addEventListener("click", async () => {
    busy(true);
    activateTab("tab-letter");
    try {
      const data = await runCoverLetter();
      let letter = data.letter || "";
      const tone = (toneEl?.value || "formal");
      if (letter && tone) letter = applyTone(letter, tone); // client-side tone touch-up
      showLetter(letter);
    } catch (e) {
      showLetter(`Error: ${e.message}`);
    } finally {
      busy(false);
    }
  });

  // --- Tone helper (light touch) ---
  function applyTone(text, tone) {
    if (tone === "friendly") {
      return text.replace(/Dear Hiring Team/gi, "Hi there, Hiring Team");
    }
    if (tone === "confident") {
      return text.replace(/I'm excited to apply/gi, "I’m confident I’m a strong fit for");
    }
    return text; // formal (no change)
  }

  // --- Copy letter ---
  btnCopy?.addEventListener("click", async () => {
    const text = letterEl?.textContent || "";
    try {
      await navigator.clipboard.writeText(text);
      btnCopy.textContent = "Copied!";
      setTimeout(() => (btnCopy.textContent = "Copy"), 900);
    } catch {
      alert("Copy failed. Select text and press Ctrl/Cmd+C.");
    }
  });

  // --- Download as .doc ---
  btnDoc?.addEventListener("click", () => {
    const htmlDoc =
      `<!DOCTYPE html><html><head><meta charset="utf-8">
        <title>Cover Letter</title></head><body>
        <pre style="font-family: -apple-system, Segoe UI, Roboto, Inter, Arial; white-space: pre-wrap; line-height: 1.5; font-size: 12pt;">${
          escapeHtml(letterEl?.textContent || "")
        }</pre></body></html>`;

    const blob = new Blob([htmlDoc], { type: "application/msword" });
    const url = URL.createObjectURL(blob);
    downloadURL(url, "Cover_Letter.doc");
  });

  // --- Download as PDF via print ---
  btnPdf?.addEventListener("click", () => {
    const doc = printFrame?.contentWindow || printFrame?.contentDocument;
    if (!doc || !printFrame) return;
    const html =
      `<!DOCTYPE html><html><head><meta charset="utf-8">
      <title>Cover Letter</title>
      <style>
        body { font-family: -apple-system, Segoe UI, Roboto, Inter, Arial; margin: 40px; color: #000; }
        .letter { white-space: pre-wrap; line-height: 1.6; font-size: 12pt; }
      </style></head>
      <body>
        <div class="letter">${escapeHtml(letterEl?.textContent || "")}</div>
        <script>setTimeout(() => { window.print(); }, 30);<\/script>
      </body></html>`;

    const frameDoc = printFrame.contentDocument || printFrame.document;
    frameDoc.open();
    frameDoc.write(html);
    frameDoc.close();
  });

  // Helpers
  function downloadURL(url, filename) {
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      URL.revokeObjectURL(url);
      a.remove();
    }, 0);
  }

  function escapeHtml(s) {
    return (s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function activateTab(id) {
    tabs.forEach(t => t.classList.remove("active"));
    panels.forEach(p => p.classList.remove("active"));
    const tabBtn = document.querySelector(`.tab[data-target="${id}"]`);
    const panel  = document.getElementById(id);
    tabBtn?.classList.add("active");
    panel?.classList.add("active");
  }

  tabs.forEach(tab => {
    tab.addEventListener("click", () => activateTab(tab.dataset.target));
  });

  console.log("Frontend ready. Backend:", API_BASE);
});
