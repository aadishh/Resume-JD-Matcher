/**
 * CareerMatch AI – Production Single Page Application Engine
 */

const STATE = {
    token: localStorage.getItem("cm_token") || null,
    user: JSON.parse(localStorage.getItem("cm_user") || "null"),
    currentView: "auth",
    currentAnalysis: null
};

// -------------------------------------------------------------
// Initialization
// -------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
    updateAuthUI();
    switchAuthTab("login");

    const hash = window.location.hash.replace("#", "");
    if (STATE.token) {
        if (hash && hash !== "auth" && document.getElementById(`view-${hash}`)) {
            navigateTo(hash);
        } else {
            navigateTo("landing");
        }
        fetchCurrentUser();
    } else {
        navigateTo("auth");
    }
});

window.addEventListener("hashchange", () => {
    const hash = window.location.hash.replace("#", "");
    if (hash && document.getElementById(`view-${hash}`) && hash !== STATE.currentView) {
        navigateTo(hash);
    }
});

// -------------------------------------------------------------
// View Navigation Router
// -------------------------------------------------------------
function navigateTo(viewName) {
    if (!STATE.token && viewName !== "auth") {
        viewName = "auth";
    } else if (STATE.token && viewName === "auth") {
        viewName = "landing";
    }

    const targetSection = document.getElementById(`view-${viewName}`);
    if (!targetSection) return;

    STATE.currentView = viewName;
    if (window.location.hash !== `#${viewName}`) {
        window.location.hash = viewName;
    }

    // Toggle active section
    document.querySelectorAll(".view-section").forEach(sec => sec.classList.remove("active"));
    targetSection.classList.add("active");

    // Toggle nav active state
    document.querySelectorAll(".nav-item").forEach(item => {
        if (item.getAttribute("data-view") === viewName) {
            item.classList.add("active");
        } else {
            item.classList.remove("active");
        }
    });

    window.scrollTo({ top: 0, behavior: "smooth" });
    toggleMobileMenu(false);

    // View-specific data fetching
    if (viewName === "dashboard" && STATE.token) {
        fetchDashboardData();
    } else if (viewName === "history" && STATE.token) {
        fetchHistoryData();
    } else if (viewName === "roadmap" && STATE.token) {
        fetchRoadmapData();
    }
}

// -------------------------------------------------------------
// Authentication System
// -------------------------------------------------------------
let authMode = "login";

function openAuthPage(mode = "login") {
    switchAuthTab(mode);
    navigateTo("auth");
    const focusId = mode === "register" ? "authFullName" : "authEmail";
    const input = document.getElementById(focusId);
    if (input) input.focus();
}

function switchAuthTab(mode) {
    authMode = mode;
    const isReg = mode === "register";
    document.getElementById("authNameGroup").style.display = isReg ? "block" : "none";
    document.getElementById("authRoleGroup").style.display = isReg ? "block" : "none";
    document.getElementById("authFullName").required = isReg;
    document.getElementById("authModalTitle").textContent = isReg ? "Create CareerMatch Account" : "Sign In to CareerMatch AI";
    document.getElementById("btnAuthSubmit").textContent = isReg ? "Create Free Account" : "Sign In";

    document.getElementById("authTabLogin").className = isReg ? "btn btn-sm btn-secondary" : "btn btn-sm btn-primary";
    document.getElementById("authTabRegister").className = isReg ? "btn btn-sm btn-primary" : "btn btn-sm btn-secondary";

    const footerPrompt = document.getElementById("authFooterPrompt");
    if (footerPrompt) {
        footerPrompt.innerHTML = isReg
            ? `Already have an account? <a href="javascript:void(0)" onclick="switchAuthTab('login')">Sign in</a>`
            : `New to CareerMatch AI? <a href="javascript:void(0)" onclick="switchAuthTab('register')">Create a free account</a>`;
    }
}

async function handleAuthSubmit(e) {
    e.preventDefault();
    const email = document.getElementById("authEmail").value.trim();
    const password = document.getElementById("authPassword").value;
    const fullName = document.getElementById("authFullName").value.trim();
    const targetRole = document.getElementById("authTargetRole").value.trim();

    const endpoint = authMode === "register" ? "/api/auth/register" : "/api/auth/login";
    const payload = authMode === "register" 
        ? { email, password, full_name: fullName, target_role: targetRole }
        : { email, password };

    try {
        const res = await fetch(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await parseJsonSafely(res);

        if (!res.ok) {
            const fallback = authMode === "register"
                ? "We couldn't create your account right now. Please try again."
                : "Unable to sign in. Please check your credentials and try again.";
            showToast(getCustomErrorMessage(res, data, fallback), "error");
            return;
        }

        if (!data || !data.token) {
            showToast("Unexpected response from server. Please try again.", "error");
            return;
        }

        STATE.token = data.token;
        STATE.user = data.user;
        localStorage.setItem("cm_token", data.token);
        localStorage.setItem("cm_user", JSON.stringify(data.user));

        document.getElementById("authPassword").value = "";
        updateAuthUI();
        showToast(authMode === "register" ? "Account registered successfully!" : "Signed in successfully!", "success");
        navigateTo("landing");
    } catch (err) {
        showToast("Network error during authentication.", "error");
    }
}

function toggleMobileMenu(forceState) {
    const mainNav = document.getElementById("mainNav");
    const btn = document.getElementById("mobileMenuBtn");
    const icon = document.getElementById("mobileMenuIcon");
    if (!mainNav || !btn) return;

    const shouldOpen = typeof forceState === "boolean"
        ? forceState
        : !mainNav.classList.contains("mobile-open");

    mainNav.classList.toggle("mobile-open", shouldOpen);
    btn.setAttribute("aria-expanded", String(shouldOpen));
    if (icon) {
        icon.className = shouldOpen ? "ph ph-x" : "ph ph-list";
    }
}

function updateAuthUI() {
    const loggedIn = !!STATE.token;
    const topNavbar = document.getElementById("topNavbar");
    if (topNavbar) {
        topNavbar.classList.toggle("is-authenticated", loggedIn);
    }
    if (!loggedIn) {
        toggleMobileMenu(false);
    }
    document.getElementById("authLoggedOut").style.display = loggedIn ? "none" : "flex";
    const loggedInDiv = document.getElementById("authLoggedIn");
    loggedInDiv.style.display = loggedIn ? "flex" : "none";

    document.getElementById("nav-roadmap-item").style.display = loggedIn ? "block" : "none";
    document.getElementById("nav-history-item").style.display = loggedIn ? "block" : "none";
    document.getElementById("nav-dash-item").style.display = loggedIn ? "block" : "none";

    if (loggedIn && STATE.user) {
        document.getElementById("userDisplayName").textContent = STATE.user.full_name || "Profile";
    }
}

function signOut() {
    STATE.token = null;
    STATE.user = null;
    localStorage.removeItem("cm_token");
    localStorage.removeItem("cm_user");
    const passwordInput = document.getElementById("authPassword");
    if (passwordInput) passwordInput.value = "";
    updateAuthUI();
    switchAuthTab("login");
    showToast("Signed out successfully.", "info");
    navigateTo("auth");
}

async function fetchCurrentUser() {
    if (!STATE.token) return;
    try {
        const res = await fetch("/api/auth/me", {
            headers: { "Authorization": `Bearer ${STATE.token}` }
        });
        if (res.ok) {
            const data = await res.json();
            STATE.user = data.user;
            localStorage.setItem("cm_user", JSON.stringify(data.user));
            updateAuthUI();
            if (data.stats) {
                renderDashboardStats(data.stats);
            }
        } else if (res.status === 401) {
            signOut();
        }
    } catch (e) {
        console.warn("Could not fetch user stats:", e);
    }
}

// -------------------------------------------------------------
// File Uploads
// -------------------------------------------------------------
async function uploadFileHelper(file) {
    const formData = new FormData();
    formData.append("file", file);

    const headers = {};
    if (STATE.token) {
        headers["Authorization"] = `Bearer ${STATE.token}`;
    }

    const res = await fetch("/api/upload", {
        method: "POST",
        headers: headers,
        body: formData
    });
    const data = await parseJsonSafely(res);
    if (!res.ok) {
        throw new Error(getCustomErrorMessage(res, data, "We couldn't upload that file. Please try a PDF, DOCX, or TXT file."));
    }
    if (!data) {
        throw new Error("We couldn't read the uploaded file. Please try again.");
    }
    return data;
}

async function handleAnalyzerFileUpload(e) {
    const file = e.target.files[0];
    if (!file) return;

    showToast(`Uploading ${file.name}...`, "info");
    try {
        const data = await uploadFileHelper(file);
        document.getElementById("analyzerText").value = data.text;
        showToast("Resume parsed successfully!", "success");
        // Automatically run ATS audit
        runResumeAudit();
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function handleMatcherResumeUpload(e) {
    const file = e.target.files[0];
    if (!file) return;

    document.getElementById("matcherResumeFileName").textContent = file.name;
    showToast(`Uploading ${file.name}...`, "info");
    try {
        const data = await uploadFileHelper(file);
        document.getElementById("matcherResumeText").value = data.text;
        showToast("Resume uploaded and extracted!", "success");
    } catch (err) {
        showToast(err.message, "error");
    }
}

// -------------------------------------------------------------
// AI Job Description Matcher
// -------------------------------------------------------------
async function runMatchAnalysis() {
    const resumeText = document.getElementById("matcherResumeText").value.trim();
    const jobText = document.getElementById("matcherJobText").value.trim();
    const jobTitle = document.getElementById("matcherJobTitle").value.trim() || "Software Engineer";
    const companyName = document.getElementById("matcherCompanyName").value.trim() || "Target Company";

    if (!resumeText) {
        showToast("Please provide or upload your resume text.", "error");
        return;
    }
    if (!jobText) {
        showToast("Please provide the target job description.", "error");
        return;
    }

    const btn = document.getElementById("btnAnalyzeMatch");
    btn.disabled = true;
    btn.innerHTML = `<i class="ph ph-spinner ph-spin"></i> Analyzing Match...`;

    const headers = { "Content-Type": "application/json" };
    if (STATE.token) {
        headers["Authorization"] = `Bearer ${STATE.token}`;
    }

    try {
        const res = await fetch("/api/match", {
            method: "POST",
            headers: headers,
            body: JSON.stringify({
                resume: resumeText,
                jobDescription: jobText,
                jobTitle: jobTitle,
                companyName: companyName
            })
        });

        const data = await parseJsonSafely(res);
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-sparkle"></i> Run Match Analysis`;

        if (!res.ok || !data) {
            showToast(getCustomErrorMessage(res, data, "We couldn't complete the match analysis right now. Please try again."), "error");
            return;
        }

        STATE.currentAnalysis = data;
        displayMatchResults(data);
        navigateTo("results");
        showToast("Match analysis complete!", "success");
    } catch (err) {
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-sparkle"></i> Run Match Analysis`;
        showToast("Network error during analysis.", "error");
    }
}

function displayMatchResults(data) {
    const score = data.match_score || 0;
    const circle = document.getElementById("resScoreCircle");
    circle.className = "score-circle " + (score >= 70 ? "high" : score >= 50 ? "medium" : "low");
    document.getElementById("resScoreNum").textContent = `${score}%`;

    document.getElementById("resJobTitleHeader").textContent = data.job_title || "Target Role";
    document.getElementById("resCompanyHeader").textContent = data.company_name || "Target Company";
    document.getElementById("resSummaryText").textContent = data.summary || "No summary available.";

    // Breakdown scores
    const bd = data.breakdown_scores || {};
    document.getElementById("resSkillsScore").textContent = `${bd.skills_score || 0} / 100`;
    document.getElementById("resExpScore").textContent = `${bd.experience_score || 0} / 100`;
    document.getElementById("resEduScore").textContent = `${bd.education_score || 0} / 100`;
    document.getElementById("resDomainScore").textContent = `${bd.domain_score || 0} / 100`;

    document.getElementById("resFormulaExplanation").textContent = data.formula_explanation || "";
    document.getElementById("resDetailedExplanation").textContent = data.detailed_explanation || "";

    // Matched skills with evidence
    const exactList = document.getElementById("resExactSkillsList");
    exactList.innerHTML = "";
    const evidenceItems = data.matched_skills_with_evidence || [];
    const exactOnes = evidenceItems.filter(e => e.status === "exact");
    document.getElementById("resExactCount").textContent = exactOnes.length;

    if (exactOnes.length > 0) {
        exactOnes.forEach(item => {
            const div = document.createElement("div");
            div.style.padding = "10px 12px";
            div.style.marginBottom = "8px";
            div.style.backgroundColor = "var(--bg-card-subtle)";
            div.style.borderRadius = "8px";
            div.style.border = "1px solid var(--border)";
            div.innerHTML = `
                <div style="font-weight:600; color:var(--success); display:flex; align-items:center; gap:6px;">
                    <i class="ph ph-check-circle"></i> ${escapeHtml(item.required_skill)}
                </div>
                <div style="font-size:0.85rem; color:var(--text-muted); margin-top:4px; font-style:italic;">
                    Evidence: "${escapeHtml(item.evidence || 'Directly verified from resume profile')}"
                </div>
            `;
            exactList.appendChild(div);
        });
    } else {
        exactList.innerHTML = `<p style="color:var(--text-muted); font-size:0.9rem;">No direct exact matches identified.</p>`;
    }

    // Related skills
    const relatedList = document.getElementById("resRelatedSkillsList");
    relatedList.innerHTML = "";
    const relatedOnes = data.related_skills || [];
    document.getElementById("resRelatedCount").textContent = relatedOnes.length;

    if (relatedOnes.length > 0) {
        relatedOnes.forEach(item => {
            const div = document.createElement("div");
            div.style.padding = "10px 12px";
            div.style.marginBottom = "8px";
            div.style.backgroundColor = "var(--bg-card-subtle)";
            div.style.borderRadius = "8px";
            div.style.border = "1px solid var(--border)";
            div.innerHTML = `
                <div style="font-weight:600; color:var(--info); display:flex; align-items:center; gap:6px;">
                    <i class="ph ph-arrows-split"></i> Required: ${escapeHtml(item.required_skill)}
                    <span style="font-size:0.8rem; font-weight:normal; color:var(--text-muted);">(Matched with: ${escapeHtml(item.candidate_skill || 'Related stack')})</span>
                </div>
                <div style="font-size:0.85rem; color:var(--text-muted); margin-top:4px;">
                    ${escapeHtml(item.explanation || 'Related architecture')}
                </div>
            `;
            relatedList.appendChild(div);
        });
    } else {
        relatedList.innerHTML = `<p style="color:var(--text-muted); font-size:0.9rem;">No related or transferable skills detected.</p>`;
    }

    // Missing skills
    const missingList = document.getElementById("resMissingSkillsList");
    missingList.innerHTML = "";
    const missingSkills = data.missing_skills || [];
    document.getElementById("resMissingCount").textContent = missingSkills.length;

    if (missingSkills.length > 0) {
        missingSkills.forEach(skill => {
            const span = document.createElement("span");
            span.className = "skill-tag missing";
            span.innerHTML = `<i class="ph ph-x"></i> ${escapeHtml(skill)}`;
            missingList.appendChild(span);
        });
    } else {
        missingList.innerHTML = `<p style="color:var(--success); font-size:0.9rem;">None! You meet all required skills for this job.</p>`;
    }

    // Recommendations
    const recsList = document.getElementById("resRecommendationsList");
    recsList.innerHTML = "";
    const recs = data.recommendations || [];
    if (recs.length > 0) {
        recs.forEach(r => {
            const li = document.createElement("li");
            li.textContent = r;
            recsList.appendChild(li);
        });
    } else {
        recsList.innerHTML = `<li>Review portfolio and submit your application with confidence!</li>`;
    }

    // Also populate roadmap view with items from this analysis
    if (data.learning_roadmap && data.learning_roadmap.length > 0) {
        renderRoadmapItems(data.learning_roadmap);
    }
}

// -------------------------------------------------------------
// ATS Resume Analyzer
// -------------------------------------------------------------
async function runResumeAudit() {
    const resumeText = document.getElementById("analyzerText").value.trim();
    if (!resumeText) {
        showToast("Please paste or upload your resume text.", "error");
        return;
    }

    const btn = document.getElementById("btnRunAudit");
    btn.disabled = true;
    btn.innerHTML = `<i class="ph ph-spinner ph-spin"></i> Auditing Document...`;

    try {
        const res = await fetch("/api/resume/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ resume: resumeText })
        });
        const data = await parseJsonSafely(res);
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-shield-check"></i> Run Comprehensive ATS Audit`;

        if (!res.ok || !data) {
            showToast(getCustomErrorMessage(res, data, "We couldn't complete the ATS audit right now. Please try again."), "error");
            return;
        }

        displayAtsAuditResults(data.quality_audit);
        showToast("ATS audit finished!", "success");
    } catch (err) {
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-shield-check"></i> Run Comprehensive ATS Audit`;
        showToast("Network error during audit.", "error");
    }
}

function displayAtsAuditResults(audit) {
    document.getElementById("analyzerResults").style.display = "block";
    const score = audit.ats_score || 0;

    const circle = document.getElementById("atsScoreCircle");
    circle.className = "score-circle " + (score >= 75 ? "high" : score >= 50 ? "medium" : "low");
    document.getElementById("atsScoreNum").textContent = `${score}%`;

    document.getElementById("atsSummaryText").textContent = 
        `Length: ${audit.word_count} words (${audit.length_status}). Sections detected: ${audit.sections.present.length} / 5.`;

    // Sections
    const secList = document.getElementById("atsSectionsList");
    secList.innerHTML = "";
    const allSections = ["Summary / Objective", "Work Experience", "Education", "Skills", "Projects"];
    allSections.forEach(s => {
        const isPresent = audit.sections.present.includes(s);
        const li = document.createElement("li");
        li.style.display = "flex";
        li.style.alignItems = "center";
        li.style.gap = "8px";
        li.style.fontSize = "0.95rem";
        li.innerHTML = isPresent
            ? `<i class="ph ph-check-circle" style="color:var(--success); font-size:1.2rem;"></i> <span>${s}</span>`
            : `<i class="ph ph-x-circle" style="color:var(--danger); font-size:1.2rem;"></i> <span style="color:var(--text-muted);">${s} (Missing)</span>`;
        secList.appendChild(li);
    });

    // Metrics & Verbs
    document.getElementById("atsMetricsCount").textContent = audit.metrics_found_count || 0;
    const verbsList = document.getElementById("atsVerbsList");
    verbsList.innerHTML = "";
    if (audit.action_verbs_found && audit.action_verbs_found.length > 0) {
        audit.action_verbs_found.forEach(v => {
            const span = document.createElement("span");
            span.className = "skill-tag exact";
            span.textContent = v;
            verbsList.appendChild(span);
        });
    } else {
        verbsList.innerHTML = `<span style="color:var(--text-muted); font-size:0.85rem;">No strong action verbs identified.</span>`;
    }

    // Improvements
    const impList = document.getElementById("atsImprovementsList");
    impList.innerHTML = "";
    (audit.weaknesses || []).forEach(w => {
        const li = document.createElement("li");
        li.textContent = w;
        impList.appendChild(li);
    });

    document.getElementById("analyzerResults").scrollIntoView({ behavior: "smooth" });
}

// -------------------------------------------------------------
// Resume Bullet & Summary Optimizer
// -------------------------------------------------------------
async function rewriteBulletPoint() {
    const bullet = document.getElementById("optBulletInput").value.trim();
    const role = document.getElementById("optTargetRole").value.trim();

    if (!bullet) {
        showToast("Please enter a bullet point to rewrite.", "error");
        return;
    }

    const btn = document.getElementById("btnRewriteBullet");
    btn.disabled = true;
    btn.innerHTML = `<i class="ph ph-spinner ph-spin"></i> Rewriting...`;

    try {
        const res = await fetch("/api/optimizer/bullet", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ bullet: bullet, target_role: role })
        });
        const data = await parseJsonSafely(res);
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-sparkle"></i> Rewrite Bullet Point`;

        if (!res.ok || !data) {
            showToast(getCustomErrorMessage(res, data, "We couldn't rewrite that bullet point right now. Please try again."), "error");
            return;
        }

        displayBulletRewrites(data);
    } catch (e) {
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-sparkle"></i> Rewrite Bullet Point`;
        showToast("Network error during bullet optimization.", "error");
    }
}

function displayBulletRewrites(data) {
    document.getElementById("optBulletPlaceholder").style.display = "none";
    const resDiv = document.getElementById("optBulletResults");
    resDiv.style.display = "block";

    document.getElementById("optCritiqueText").textContent = data.critique || "Enhanced with active verbs and quantifiable accomplishment frameworks.";

    const list = document.getElementById("optBulletOptionsList");
    list.innerHTML = "";

    (data.improved_bullets || []).forEach((b, idx) => {
        const card = document.createElement("div");
        card.style.padding = "14px";
        card.style.backgroundColor = "var(--bg-card-subtle)";
        card.style.border = "1px solid var(--border)";
        card.style.borderRadius = "8px";
        card.style.display = "flex";
        card.style.alignItems = "flex-start";
        card.style.justifyContent = "space-between";
        card.style.gap = "12px";

        card.innerHTML = `
            <div style="flex:1; font-size:0.95rem; line-height:1.5;">${escapeHtml(b)}</div>
            <button class="btn btn-secondary btn-sm" onclick="copyToClipboard('${escapeAttr(b)}')">
                <i class="ph ph-copy"></i> Copy
            </button>
        `;
        list.appendChild(card);
    });
}

async function enhanceProfessionalSummary() {
    const summary = document.getElementById("optSummaryInput").value.trim();
    if (!summary) {
        showToast("Please enter a summary to optimize.", "error");
        return;
    }

    try {
        const res = await fetch("/api/optimizer/summary", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ summary: summary, target_role: "Software Professional" })
        });
        const data = await parseJsonSafely(res);
        if (!res.ok || !data) {
            showToast(getCustomErrorMessage(res, data, "We couldn't optimize your summary right now. Please try again."), "error");
            return;
        }
        document.getElementById("optSummaryResultBox").style.display = "block";
        document.getElementById("optSummaryText").textContent = data.optimized_summary;
        showToast("Summary optimized!", "success");
    } catch (e) {
        showToast("Error optimizing summary.", "error");
    }
}

// -------------------------------------------------------------
// Multiple Job Comparison
// -------------------------------------------------------------
let compareSlotCount = 2;

function addJobComparisonSlot() {
    if (compareSlotCount >= 6) {
        showToast("Maximum of 6 job descriptions allowed simultaneously.", "warning");
        return;
    }
    compareSlotCount++;
    const container = document.getElementById("compareSlotsContainer");
    const div = document.createElement("div");
    div.className = "card";
    div.style.margin = "0";
    div.style.backgroundColor = "var(--bg-card-subtle)";
    div.innerHTML = `
        <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
            <strong>Job #${compareSlotCount}</strong>
        </div>
        <div class="form-grid-2">
            <input type="text" class="form-control comp-company" placeholder="Company">
            <input type="text" class="form-control comp-title" placeholder="Job Title">
        </div>
        <textarea class="form-control comp-text" rows="4" placeholder="Paste job description #${compareSlotCount}..."></textarea>
    `;
    container.appendChild(div);
}

async function runJobComparison() {
    const resumeText = document.getElementById("compareResumeText").value.trim();
    if (!resumeText) {
        showToast("Please provide candidate resume text.", "error");
        return;
    }

    const companyInputs = document.querySelectorAll(".comp-company");
    const titleInputs = document.querySelectorAll(".comp-title");
    const textInputs = document.querySelectorAll(".comp-text");

    const jobs = [];
    for (let i = 0; i < textInputs.length; i++) {
        const text = textInputs[i].value.trim();
        if (text) {
            jobs.push({
                company: companyInputs[i].value.trim() || `Company #${i+1}`,
                title: titleInputs[i].value.trim() || `Role #${i+1}`,
                text: text
            });
        }
    }

    if (jobs.length === 0) {
        showToast("Please enter at least one job description.", "error");
        return;
    }

    const btn = document.getElementById("btnRunComparison");
    btn.disabled = true;
    btn.innerHTML = `<i class="ph ph-spinner ph-spin"></i> Comparing Opportunities...`;

    try {
        const res = await fetch("/api/jobs/compare", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ resume: resumeText, jobs: jobs })
        });
        const data = await parseJsonSafely(res);
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-scales"></i> Run Multi-Job Comparison`;

        if (!res.ok || !data) {
            showToast(getCustomErrorMessage(res, data, "We couldn't complete the job comparison right now. Please try again."), "error");
            return;
        }

        displayComparisonResults(data.comparisons || []);
        showToast("Comparison matrix generated!", "success");
    } catch (e) {
        btn.disabled = false;
        btn.innerHTML = `<i class="ph ph-scales"></i> Run Multi-Job Comparison`;
        showToast("Network error during comparison.", "error");
    }
}

function displayComparisonResults(comparisons) {
    const sec = document.getElementById("compareResultsSection");
    sec.style.display = "block";
    const container = document.getElementById("compareResultsCards");
    container.innerHTML = "";

    comparisons.forEach((c, idx) => {
        const card = document.createElement("div");
        card.className = "card";
        const score = c.match_score || 0;
        const color = score >= 70 ? "var(--success)" : score >= 50 ? "var(--warning)" : "var(--danger)";

        card.innerHTML = `
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                <span class="badge-pill" style="margin:0;">Rank #${idx + 1}</span>
                <span style="font-size:1.6rem; font-weight:800; color:${color};">${score}%</span>
            </div>
            <h3 style="font-size:1.15rem; margin-bottom:4px;">${escapeHtml(c.job_title)}</h3>
            <div style="color:var(--text-muted); font-size:0.9rem; margin-bottom:12px;">${escapeHtml(c.company_name)}</div>
            <p style="font-size:0.9rem; line-height:1.5; margin-bottom:14px; color:var(--text-muted);">${escapeHtml(c.summary)}</p>
            <div style="margin-bottom:8px; font-size:0.85rem; font-weight:600;">Matched Skills (${c.matched_skills.length}):</div>
            <div class="skills-wrapper" style="margin-bottom:12px;">
                ${c.matched_skills.slice(0, 4).map(s => `<span class="skill-tag exact">${escapeHtml(s)}</span>`).join('')}
            </div>
            <div style="margin-bottom:8px; font-size:0.85rem; font-weight:600; color:var(--danger);">Missing Skills:</div>
            <div class="skills-wrapper">
                ${c.missing_skills.slice(0, 3).map(s => `<span class="skill-tag missing">${escapeHtml(s)}</span>`).join('')}
            </div>
        `;
        container.appendChild(card);
    });

    sec.scrollIntoView({ behavior: "smooth" });
}

// -------------------------------------------------------------
// Learning Roadmap & Skill Gaps
// -------------------------------------------------------------
async function fetchRoadmapData() {
    try {
        const res = await fetch("/api/roadmap", {
            headers: { "Authorization": `Bearer ${STATE.token}` }
        });
        if (res.ok) {
            const data = await res.json();
            renderRoadmapItems(data.roadmap || []);
        }
    } catch (e) {
        console.error("Roadmap fetch error:", e);
    }
}

function renderRoadmapItems(items) {
    const container = document.getElementById("roadmapItemsList");
    container.innerHTML = "";

    if (!items || items.length === 0) {
        container.innerHTML = `<p style="color:var(--text-muted); text-align:center; padding:30px;">No skill gaps recorded. Run a Job Match to generate your roadmap.</p>`;
        return;
    }

    items.forEach(item => {
        const div = document.createElement("div");
        div.className = "card";
        div.style.margin = "0";
        div.style.backgroundColor = "var(--bg-card-subtle)";

        const isCompleted = item.completed === 1;
        const priorityColor = item.priority === "High" ? "var(--danger)" : item.priority === "Medium" ? "var(--warning)" : "var(--info)";

        div.innerHTML = `
            <div class="roadmap-item-header">
                <div style="display:flex; align-items:center; gap:10px; min-width:0;">
                    <input type="checkbox" ${isCompleted ? 'checked' : ''} style="width:18px; height:18px; cursor:pointer; flex-shrink:0;" onchange="toggleSkillGap('${item.id || ''}', this)">
                    <h3 style="font-size:1.15rem; ${isCompleted ? 'text-decoration:line-through; opacity:0.6;' : ''}">
                        ${escapeHtml(item.skill_name)}
                    </h3>
                </div>
                <span class="skill-tag" style="border-color:${priorityColor}; color:${priorityColor};">${escapeHtml(item.priority || 'Medium')} Priority</span>
            </div>
            <p class="roadmap-item-body" style="font-size:0.92rem; color:var(--text-muted); margin-bottom:12px; padding-left:28px;">
                ${escapeHtml(item.why_it_matters || '')}
            </p>
            <div class="roadmap-item-body" style="padding-left:28px;">
                <div style="font-size:0.85rem; font-weight:600; margin-bottom:6px;">Curated Free Learning Resources:</div>
                <ul style="padding-left:18px; margin-bottom:12px; font-size:0.9rem;">
                    ${(item.free_resources || []).map(r => `
                        <li><a href="${escapeAttr(r.url)}" target="_blank" rel="noopener" style="color:var(--primary); text-decoration:none; font-weight:500;">
                            ${escapeHtml(r.title)}
                        </a> <span style="font-size:0.75rem; color:var(--text-muted);">(${escapeHtml(r.type || 'Resource')})</span></li>
                    `).join('')}
                </ul>
                <div style="font-size:0.85rem; font-weight:600; margin-bottom:6px;">Practical Portfolio Project Ideas:</div>
                <ul style="padding-left:18px; font-size:0.9rem; color:var(--text-muted);">
                    ${(item.practical_project_ideas || []).map(p => `<li>${escapeHtml(p)}</li>`).join('')}
                </ul>
            </div>
        `;
        container.appendChild(div);
    });
}

async function toggleSkillGap(gapId, checkbox) {
    if (!gapId || !STATE.token) return;
    try {
        const res = await fetch(`/api/roadmap/${gapId}/toggle`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${STATE.token}` }
        });
        const data = await parseJsonSafely(res);
        if (!res.ok) {
            checkbox.checked = !checkbox.checked;
            showToast(getCustomErrorMessage(res, data, "Couldn't update skill progress. Please try again."), "error");
            return;
        }
        showToast(checkbox.checked ? "Skill marked as completed!" : "Skill marked in progress.", "success");
        fetchCurrentUser(); // refresh stats
    } catch (e) {
        showToast("Failed to update status", "error");
    }
}

// -------------------------------------------------------------
// History
// -------------------------------------------------------------
async function fetchHistoryData() {
    try {
        const res = await fetch("/api/history", {
            headers: { "Authorization": `Bearer ${STATE.token}` }
        });
        if (res.ok) {
            const data = await res.json();
            renderHistoryList(data.history || []);
        }
    } catch (e) {
        console.error("History fetch error:", e);
    }
}

function renderHistoryList(history) {
    const container = document.getElementById("historyReportsList");
    container.innerHTML = "";

    if (!history || history.length === 0) {
        container.innerHTML = `<p style="color:var(--text-muted); text-align:center; padding:30px;">No previous match analyses found.</p>`;
        return;
    }

    history.forEach(item => {
        const div = document.createElement("div");
        div.className = "history-item-card";

        const score = item.overall_score || 0;
        const color = score >= 70 ? "var(--success)" : score >= 50 ? "var(--warning)" : "var(--danger)";

        div.innerHTML = `
            <div style="min-width:0; flex:1;">
                <div style="font-weight:600; font-size:1.05rem;">${escapeHtml(item.job_title)} @ ${escapeHtml(item.company_name)}</div>
                <div style="font-size:0.85rem; color:var(--text-muted); margin-top:2px;">
                    Resume: ${escapeHtml(item.resume_filename || 'Default')} • ${item.created_at}
                </div>
            </div>
            <div class="history-item-actions">
                <span style="font-size:1.5rem; font-weight:800; color:${color};">${score}%</span>
                <button class="btn btn-secondary btn-sm" onclick="loadHistoryItem('${item.id}')">View</button>
                <button class="btn btn-secondary btn-sm" style="color:var(--danger);" onclick="deleteHistoryItem('${item.id}')">
                    <i class="ph ph-trash"></i>
                </button>
            </div>
        `;
        container.appendChild(div);
    });
}

async function loadHistoryItem(id) {
    try {
        const res = await fetch(`/api/history/${id}`, {
            headers: { "Authorization": `Bearer ${STATE.token}` }
        });
        const data = await parseJsonSafely(res);
        if (!res.ok || !data) {
            showToast(getCustomErrorMessage(res, data, "Couldn't load that analysis report. Please try again."), "error");
            return;
        }
        displayMatchResults(data.analysis);
        navigateTo("results");
    } catch (e) {
        showToast("Failed to load analysis.", "error");
    }
}

async function deleteHistoryItem(id) {
    if (!confirm("Are you sure you want to delete this analysis report?")) return;
    try {
        const res = await fetch(`/api/history/${id}`, {
            method: "DELETE",
            headers: { "Authorization": `Bearer ${STATE.token}` }
        });
        const data = await parseJsonSafely(res);
        if (!res.ok) {
            showToast(getCustomErrorMessage(res, data, "Couldn't delete that report. Please try again."), "error");
            return;
        }
        showToast("Report deleted.", "info");
        fetchHistoryData();
    } catch (e) {
        showToast("Failed to delete.", "error");
    }
}

// -------------------------------------------------------------
// Dashboard Rendering
// -------------------------------------------------------------
async function fetchDashboardData() {
    await fetchCurrentUser();
    try {
        const res = await fetch("/api/history", {
            headers: { "Authorization": `Bearer ${STATE.token}` }
        });
        if (res.ok) {
            const data = await res.json();
            const list = document.getElementById("dashRecentHistoryList");
            list.innerHTML = "";
            const items = (data.history || []).slice(0, 3);
            if (items.length === 0) {
                list.innerHTML = `<p style="color:var(--text-muted); text-align:center; padding:20px;">No analyses recorded yet.</p>`;
            } else {
                items.forEach(item => {
                    const div = document.createElement("div");
                    div.className = "dash-history-item";
                    div.innerHTML = `
                        <div style="min-width:0; flex:1;">
                            <strong>${escapeHtml(item.job_title)}</strong> @ ${escapeHtml(item.company_name)}
                            <div style="font-size:0.8rem; color:var(--text-muted);">${item.created_at}</div>
                        </div>
                        <button class="btn btn-secondary btn-sm" onclick="loadHistoryItem('${item.id}')">View</button>
                    `;
                    list.appendChild(div);
                });
            }
        }
    } catch (e) {
        console.error("Dashboard history error:", e);
    }
}

function renderDashboardStats(stats) {
    document.getElementById("dashTotalResumes").textContent = stats.total_resumes || 0;
    document.getElementById("dashTotalAnalyses").textContent = stats.total_analyses || 0;
    document.getElementById("dashTotalGaps").textContent = stats.total_skill_gaps || 0;
    document.getElementById("dashCompletedSkills").textContent = stats.completed_skills || 0;
}

// -------------------------------------------------------------
// Utilities
// -------------------------------------------------------------
async function parseJsonSafely(res) {
    try {
        return await res.json();
    } catch {
        return null;
    }
}

function getCustomErrorMessage(res, data, fallback) {
    if (!res) return fallback;
    if (res.status >= 500) return fallback;
    if (res.status === 413) return "File is too large. Please upload a document under 16 MB.";
    if (res.status === 429) return "Too many requests right now. Please wait a moment and try again.";

    const raw = (data && (data.error || data.message)) ? String(data.error || data.message).trim() : "";
    if (!raw) {
        if (res.status === 401) return "Your session expired. Please sign in again.";
        if (res.status === 404) return "Requested item could not be found.";
        return fallback;
    }

    // Never surface technical backend exceptions/stack details directly to users
    const technicalPattern = /(traceback|exception|psycopg|sqlite|sql|errno|keyerror|typeerror|valueerror|attributeerror|stack|line \d+)/i;
    if (technicalPattern.test(raw)) {
        return fallback;
    }
    return raw;
}

function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;

    const icon = type === "success"
        ? "ph-check-circle"
        : type === "error"
            ? "ph-warning-circle"
            : type === "warning"
                ? "ph-warning"
                : "ph-info";
    toast.innerHTML = `<i class="ph ${icon}" style="font-size:1.2rem;"></i> <span>${escapeHtml(message)}</span>`;

    container.appendChild(toast);
    requestAnimationFrame(() => {
        requestAnimationFrame(() => {
            toast.classList.add("show");
        });
    });

    setTimeout(() => {
        toast.classList.remove("show");
        toast.classList.add("hide");
        setTimeout(() => toast.remove(), 350);
    }, 4000);
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast("Copied to clipboard!", "success");
    }).catch(() => {
        showToast("Could not copy text.", "error");
    });
}

function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function escapeAttr(str) {
    if (!str) return "";
    return String(str).replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}

if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
        navigator.serviceWorker.register("/sw.js").catch(() => {
            // Service worker registration is optional
        });
    });
}
