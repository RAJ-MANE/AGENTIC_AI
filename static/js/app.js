/* ═══════════════════════════════════════════════════════
   LeadForge — Client-Side Application Logic
   ═══════════════════════════════════════════════════════ */

// ── State ──
let allLeads = [];
let filteredLeads = [];
let sortColumn = "Added Date";
let sortDirection = "desc";
let selectedLeadIds = new Set();
let currentDrafts = [];

// ── Init ──
document.addEventListener("DOMContentLoaded", () => {
    refreshLeads();
});

// ═══════════════════════════════════════════
// API CALLS
// ═══════════════════════════════════════════

async function refreshLeads() {
    try {
        const res = await fetch("/api/leads");
        const data = await res.json();
        if (data.status === "ok") {
            allLeads = data.leads || [];
            updateCountryFilter();
            applyFilters();
            updateBadge();
        } else {
            showToast("Failed to load leads", "error");
        }
    } catch (err) {
        showToast("Server connection failed", "error");
        console.error(err);
    }
}

async function searchLeads() {
    const topic = document.getElementById("searchTopic").value.trim();
    const country = document.getElementById("searchCountry").value;

    if (!topic) {
        showToast("Please enter a topic to search", "error");
        document.getElementById("searchTopic").focus();
        return;
    }

    showLoading(true);

    try {
        const res = await fetch("/api/search-leads", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ topic, country }),
        });
        const data = await res.json();

        showLoading(false);

        if (data.status === "ok") {
            showToast(`${data.count} leads found for "${topic}"`, "success");
            if (data.notes && data.notes.length > 0) {
                data.notes.forEach(note => showToast(note, "info"));
            }
            refreshLeads();
        } else {
            showToast(data.message || "Search failed", "error");
        }
    } catch (err) {
        showLoading(false);
        showToast("Search failed — check server logs", "error");
        console.error(err);
    }
}

async function submitAddLead(e) {
    e.preventDefault();

    const data = {
        Name: document.getElementById("addName").value.trim(),
        Email: document.getElementById("addEmail").value.trim(),
        Phone: document.getElementById("addPhone").value.trim(),
        Company: document.getElementById("addCompany").value.trim(),
        Title: document.getElementById("addTitle").value.trim(),
        Country: document.getElementById("addCountry").value,
        Notes: document.getElementById("addNotes").value.trim(),
    };

    try {
        const res = await fetch("/api/leads", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data),
        });
        const result = await res.json();

        if (result.status === "ok") {
            showToast("Lead added successfully", "success");
            closeModal("addLeadModal");
            document.getElementById("addLeadForm").reset();
            refreshLeads();
        } else {
            showToast(result.message || "Failed to add lead", "error");
        }
    } catch (err) {
        showToast("Failed to add lead", "error");
        console.error(err);
    }
}

async function deleteLead(id, name) {
    if (!confirm(`Delete lead "${name || id}"?`)) return;

    try {
        const res = await fetch(`/api/leads/${id}`, { method: "DELETE" });
        const data = await res.json();

        if (data.status === "ok") {
            showToast("Lead deleted", "success");
            refreshLeads();
        } else {
            showToast(data.message || "Failed to delete", "error");
        }
    } catch (err) {
        showToast("Failed to delete lead", "error");
        console.error(err);
    }
}

async function triggerFollowUps() {
    if (!confirm("This will send automated follow-up emails to all leads that haven't replied. Proceed?")) return;

    showLoading(true, "🔁 Sending Follow-ups...", "The AI is checking lead status and sending follow-up emails via SMTP...");

    try {
        const res = await fetch("/api/trigger-followups", { method: "POST" });
        const data = await res.json();

        showLoading(false);
        if (data.status === "ok") {
            showToast(data.message, data.count > 0 ? "success" : "info");
            refreshLeads();
        } else {
            showToast(data.message || "Failed to trigger follow-ups", "error");
        }
    } catch (err) {
        showLoading(false);
        showToast("Failed to trigger follow-ups", "error");
        console.error(err);
    }
}

async function pushToCRM() {
    const selected = getSelectedLeads();
    if (selected.length === 0) {
        showToast("Please select at least one lead to push to CRM", "error");
        return;
    }

    showLoading(true, "🔗 Syncing to CRM...", `Pushing ${selected.length} leads to HubSpot...`);

    try {
        const res = await fetch("/api/push-to-crm", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ leads: selected, crm: "HubSpot" })
        });
        const data = await res.json();

        showLoading(false);
        if (data.status === "ok") {
            showToast(data.message, "success");
            clearSelection();
            refreshLeads();
        } else {
            showToast(data.message || "Failed to push to CRM", "error");
        }
    } catch (err) {
        showLoading(false);
        showToast("Failed to push to CRM", "error");
        console.error(err);
    }
}

function exportCSV() {
    window.location.href = "/api/export-csv";
    showToast("Exporting leads as CSV...", "info");
}

async function uploadCSV(file) {
    const statusEl = document.getElementById("importStatus");
    const statusText = document.getElementById("importStatusText");

    statusEl.style.display = "flex";
    statusText.textContent = `Importing ${file.name}...`;

    const formData = new FormData();
    formData.append("file", file);

    try {
        const res = await fetch("/api/import-csv", {
            method: "POST",
            body: formData,
        });
        const data = await res.json();

        statusEl.style.display = "none";

        if (data.status === "ok") {
            showToast(data.message, "success");
            closeModal("importModal");
            refreshLeads();
        } else {
            showToast(data.message || "Import failed", "error");
        }
    } catch (err) {
        statusEl.style.display = "none";
        showToast("Import failed", "error");
        console.error(err);
    }
}


// ═══════════════════════════════════════════
// TABLE RENDERING
// ═══════════════════════════════════════════

function applyFilters() {
    const countryFilter = document.getElementById("filterCountry").value.toLowerCase();
    const searchText = document.getElementById("filterSearch").value.toLowerCase();

    filteredLeads = allLeads.filter(lead => {
        const matchCountry = countryFilter === "all" || (lead.Country || "").toLowerCase() === countryFilter;
        const matchSearch = !searchText ||
            (lead.Name || "").toLowerCase().includes(searchText) ||
            (lead.Company || "").toLowerCase().includes(searchText) ||
            (lead.Email || "").toLowerCase().includes(searchText) ||
            (lead.Title || "").toLowerCase().includes(searchText);
        return matchCountry && matchSearch;
    });

    // Sort
    filteredLeads.sort((a, b) => {
        let aVal = (a[sortColumn] || "").toString().toLowerCase();
        let bVal = (b[sortColumn] || "").toString().toLowerCase();
        if (aVal < bVal) return sortDirection === "asc" ? -1 : 1;
        if (aVal > bVal) return sortDirection === "asc" ? 1 : -1;
        return 0;
    });

    renderTable();
}

function sortTable(column) {
    if (sortColumn === column) {
        sortDirection = sortDirection === "asc" ? "desc" : "asc";
    } else {
        sortColumn = column;
        sortDirection = "asc";
    }
    applyFilters();
}

function renderTable() {
    const tbody = document.getElementById("leadsTableBody");
    const emptyState = document.getElementById("tableEmpty");
    const tableWrapper = document.querySelector(".table-wrapper");

    if (filteredLeads.length === 0) {
        tbody.innerHTML = "";
        emptyState.style.display = "block";
        tableWrapper.style.display = "none";
        return;
    }

    emptyState.style.display = "none";
    tableWrapper.style.display = "block";

    tbody.innerHTML = filteredLeads.map(lead => {
        const sourceClass = getSourceClass(lead.Source);
        const checked = selectedLeadIds.has(lead.ID) ? "checked" : "";
        return `<tr class="${checked ? 'row-selected' : ''}">
            <td><input type="checkbox" class="lead-cb" data-id="${escapeHtml(lead.ID)}" ${checked} onchange="toggleLeadSelect(this)"></td>
            <td>${escapeHtml(lead.Name || "—")}</td>
            <td>${escapeHtml(lead.Email || "—")}</td>
            <td>${escapeHtml(lead.Phone || "—")}</td>
            <td>${escapeHtml(lead.Company || "—")}</td>
            <td>${escapeHtml(lead.Title || "—")}</td>
            <td>${escapeHtml(lead.Country || "—")}</td>
            <td>${getScoreBadge(lead.Score)}</td>
            <td><span class="status-badge status-${(lead.Status || "new").toLowerCase()}">${escapeHtml(lead.Status || "New")}</span></td>
            <td><span class="engagement-text">👁️ ${lead.Opens || 0} &nbsp; 🖱️ ${lead.Clicks || 0}</span></td>
            <td><span class="source-badge ${sourceClass}">${escapeHtml(lead.Source || "—")}</span></td>
            <td>${escapeHtml(lead["Added Date"] || "—")}</td>
            <td>
                <button class="btn btn-danger" onclick="deleteLead('${escapeHtml(lead.ID)}', '${escapeHtml(lead.Name || "")}')">🗑️</button>
            </td>
        </tr>`;
    }).join("");
}

function getScoreBadge(score) {
    if (!score && score !== 0) return "—";
    const s = parseInt(score);
    if (isNaN(s)) return escapeHtml(score);
    let cls = "score-low";
    if (s >= 80) cls = "score-high";
    else if (s >= 50) cls = "score-med";
    return `<span class="score-badge ${cls}">${s}</span>`;
}

function getSourceClass(source) {
    if (!source) return "";
    const s = source.toLowerCase();
    if (s.includes("ai") || s.includes("linkedin")) return "source-ai";
    if (s.includes("csv")) return "source-csv";
    return "source-manual";
}

function updateBadge() {
    document.getElementById("totalLeadCount").textContent = allLeads.length;
}

function updateCountryFilter() {
    const select = document.getElementById("filterCountry");
    const currentVal = select.value;

    const countries = [...new Set(
        allLeads.map(l => l.Country).filter(c => c && c.trim())
    )].sort();

    // Preserve "All" + add dynamic countries
    select.innerHTML = '<option value="all">All Countries</option>';
    countries.forEach(c => {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        select.appendChild(opt);
    });

    // Restore selection
    if (currentVal) select.value = currentVal;
}


// ═══════════════════════════════════════════
// MODALS
// ═══════════════════════════════════════════

function openAddLeadModal() {
    document.getElementById("addLeadModal").classList.add("active");
}

function openImportModal() {
    document.getElementById("importModal").classList.add("active");
    document.getElementById("importStatus").style.display = "none";
}

function closeModal(id) {
    document.getElementById(id).classList.remove("active");
}

// Close modals on overlay click
document.addEventListener("click", (e) => {
    if (e.target.classList.contains("modal-overlay")) {
        e.target.classList.remove("active");
    }
});

// Close modals on Escape key
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        document.querySelectorAll(".modal-overlay.active").forEach(m => m.classList.remove("active"));
    }
});


// ═══════════════════════════════════════════
// DRAG & DROP
// ═══════════════════════════════════════════

function handleDragOver(e) {
    e.preventDefault();
    e.currentTarget.classList.add("drag-over");
}

function handleDragLeave(e) {
    e.currentTarget.classList.remove("drag-over");
}

function handleDrop(e) {
    e.preventDefault();
    e.currentTarget.classList.remove("drag-over");
    const file = e.dataTransfer.files[0];
    if (file && file.name.endsWith(".csv")) {
        uploadCSV(file);
    } else {
        showToast("Please drop a .csv file", "error");
    }
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) uploadCSV(file);
}


// ═══════════════════════════════════════════
// LOADING & TOASTS
// ═══════════════════════════════════════════

function showLoading(show, title, text) {
    const overlay = document.getElementById("loadingOverlay");
    if (show) {
        if (title) document.getElementById("loadingTitle").textContent = title;
        if (text) document.getElementById("loadingText").textContent = text;
        overlay.classList.add("active");
    } else {
        overlay.classList.remove("active");
        // Reset defaults
        document.getElementById("loadingTitle").textContent = "🤖 AI is searching for leads...";
        document.getElementById("loadingText").textContent = "Scanning company databases and LinkedIn. If rate-limited, the AI agent will generate leads (may take up to 60 seconds).";
    }
}

function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    const icons = { success: "✅", error: "❌", info: "ℹ️" };

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span class="toast-icon">${icons[type] || "ℹ️"}</span><span>${escapeHtml(message)}</span>`;

    container.appendChild(toast);

    // Remove after animation
    setTimeout(() => {
        if (toast.parentNode) toast.remove();
    }, 4000);
}


// ═══════════════════════════════════════════
// UTILS
// ═══════════════════════════════════════════

function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


// ═══════════════════════════════════════════
// LEAD SELECTION & OUTREACH
// ═══════════════════════════════════════════

function toggleLeadSelect(checkbox) {
    const id = checkbox.dataset.id;
    if (checkbox.checked) {
        selectedLeadIds.add(id);
    } else {
        selectedLeadIds.delete(id);
    }
    checkbox.closest("tr").classList.toggle("row-selected", checkbox.checked);
    updateOutreachBar();
}

function toggleSelectAll(checkbox) {
    const allCheckboxes = document.querySelectorAll(".lead-cb");
    allCheckboxes.forEach(cb => {
        cb.checked = checkbox.checked;
        const id = cb.dataset.id;
        if (checkbox.checked) {
            selectedLeadIds.add(id);
        } else {
            selectedLeadIds.delete(id);
        }
        cb.closest("tr").classList.toggle("row-selected", checkbox.checked);
    });
    updateOutreachBar();
}

function clearSelection() {
    selectedLeadIds.clear();
    document.querySelectorAll(".lead-cb").forEach(cb => {
        cb.checked = false;
        cb.closest("tr").classList.remove("row-selected");
    });
    const selectAll = document.getElementById("selectAll");
    if (selectAll) selectAll.checked = false;
    updateOutreachBar();
}

function updateOutreachBar() {
    const bar = document.getElementById("outreachBar");
    const count = selectedLeadIds.size;
    document.getElementById("selectedCount").textContent = count;
    bar.style.display = count > 0 ? "flex" : "none";
}

function getSelectedLeads() {
    return allLeads.filter(l => selectedLeadIds.has(l.ID));
}

async function draftEmails() {
    const selected = getSelectedLeads();
    if (selected.length === 0) {
        showToast("Select at least one lead", "error");
        return;
    }

    const topic = document.getElementById("searchTopic").value.trim() || "Business Opportunity";

    showLoading(true, "✍️ Drafting cold emails...", `The AI Outreach Agent is writing personalized emails for ${selected.length} leads. This may take 30-60 seconds.`);

    try {
        const res = await fetch("/api/draft-emails", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ leads: selected, topic }),
        });
        const data = await res.json();
        showLoading(false);

        if (data.status === "ok") {
            currentDrafts = data.drafts || [];
            if (currentDrafts.length === 0 && data.raw_output) {
                // If parsing failed, show a single draft with raw text
                currentDrafts = [{
                    to_name: selected[0]?.Name || "",
                    to_email: selected[0]?.Email || "",
                    subject: `Outreach: ${topic}`,
                    body: data.raw_output
                }];
            }
            showDraftsModal();
            showToast(`${currentDrafts.length} email draft(s) generated`, "success");
        } else {
            showToast(data.message || "Draft generation failed", "error");
        }
    } catch (err) {
        showLoading(false);
        showToast("Draft generation failed — check server logs", "error");
        console.error(err);
    }
}

function showDraftsModal() {
    const body = document.getElementById("draftsBody");

    body.innerHTML = currentDrafts.map((draft, i) => `
        <div class="draft-card glass" data-index="${i}">
            <div class="draft-header">
                <span class="draft-number">#${i + 1}</span>
                <span class="draft-to">${escapeHtml(draft.to_name)}</span>
            </div>
            <div class="draft-fields">
                <div class="input-group">
                    <label>To (Email)</label>
                    <input type="email" class="draft-email" value="${escapeHtml(draft.to_email)}" placeholder="recipient@company.com">
                </div>
                <div class="input-group">
                    <label>Subject</label>
                    <input type="text" class="draft-subject" value="${escapeHtml(draft.subject)}">
                </div>
                <div class="input-group full-width">
                    <label>Body</label>
                    <textarea class="draft-body" rows="8">${escapeHtml(draft.body)}</textarea>
                </div>
            </div>
            <div class="draft-actions">
                <button class="btn btn-primary btn-sm" onclick="sendSingleDraft(${i})">
                    📤 Send This Email
                </button>
                <span class="draft-status" id="draftStatus${i}"></span>
            </div>
        </div>
    `).join("");

    document.getElementById("draftsModal").classList.add("active");
}

async function sendSingleDraft(index) {
    const card = document.querySelector(`.draft-card[data-index="${index}"]`);
    const to_email = card.querySelector(".draft-email").value.trim();
    const subject = card.querySelector(".draft-subject").value.trim();
    const body = card.querySelector(".draft-body").value.trim();
    const statusEl = document.getElementById(`draftStatus${index}`);

    if (!to_email) {
        showToast("Please enter a recipient email address", "error");
        return;
    }

    statusEl.textContent = "Sending...";
    statusEl.className = "draft-status sending";

    try {
        const res = await fetch("/api/send-email", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ to_email, subject, body }),
        });
        const data = await res.json();

        if (data.status === "ok") {
            statusEl.textContent = "✅ Sent!";
            statusEl.className = "draft-status sent";
            showToast(`Email sent to ${to_email}`, "success");
        } else {
            statusEl.textContent = "❌ Failed";
            statusEl.className = "draft-status failed";
            showToast(data.message || "Send failed", "error");
        }
    } catch (err) {
        statusEl.textContent = "❌ Error";
        statusEl.className = "draft-status failed";
        showToast("Failed to send email", "error");
        console.error(err);
    }
}

async function sendAllDrafts() {
    const cards = document.querySelectorAll(".draft-card");
    const emails = [];

    cards.forEach(card => {
        const to_email = card.querySelector(".draft-email").value.trim();
        const subject = card.querySelector(".draft-subject").value.trim();
        const body = card.querySelector(".draft-body").value.trim();
        if (to_email && subject && body) {
            emails.push({ to_email, subject, body });
        }
    });

    if (emails.length === 0) {
        showToast("No valid emails to send", "error");
        return;
    }

    if (!confirm(`Send ${emails.length} email(s)? Make sure SMTP credentials are configured in .env`)) {
        return;
    }

    showLoading(true, "📤 Sending emails...", `Sending ${emails.length} emails via SMTP...`);

    try {
        const res = await fetch("/api/send-bulk", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ emails }),
        });
        const data = await res.json();
        showLoading(false);

        if (data.status === "ok") {
            showToast(`${data.sent} sent, ${data.failed} failed`, data.failed > 0 ? "info" : "success");
            // Update status badges on each card
            if (data.results) {
                data.results.forEach((r, i) => {
                    const statusEl = document.getElementById(`draftStatus${i}`);
                    if (statusEl) {
                        statusEl.textContent = r.status === "sent" ? "✅ Sent!" : "❌ " + (r.reason || "Failed");
                        statusEl.className = `draft-status ${r.status === "sent" ? "sent" : "failed"}`;
                    }
                });
            }
        } else {
            showToast(data.message || "Bulk send failed", "error");
        }
    } catch (err) {
        showLoading(false);
        showToast("Bulk send failed", "error");
        console.error(err);
    }
}
