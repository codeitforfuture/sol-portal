function escapeHtml(s) {
  const d = document.createElement("div");
  d.textContent = s == null ? "" : String(s);
  return d.innerHTML;
}

function showError(msg) {
  const box = document.getElementById("errorBox");
  if (box) { box.style.display = "block"; box.textContent = msg; } else { alert(msg); }
}

async function initDashboard(role) {
  const expectations = { admin: ["TIC"], faculty: ["INTERNAL", "EXTERNAL"], principal: ["PRINCIPAL"] };
  const user = guard(expectations[role]);
  if (!user) return;

  const nameEl = document.getElementById("userName");
  if (nameEl) nameEl.textContent = user.full_name;
  const roleBadge = document.getElementById("roleBadge");
  if (roleBadge) roleBadge.textContent = user.role;

  let statsUrl, studentsUrl;
  if (role === "admin") { statsUrl = "/admin/dashboard"; studentsUrl = "/admin/students"; }
  else if (role === "faculty") { statsUrl = "/faculty/dashboard"; studentsUrl = "/faculty/students"; }
  else { statsUrl = "/principal/dashboard"; studentsUrl = null; }

  const reqs = [apiFetch(statsUrl)];
  if (studentsUrl) reqs.push(apiFetch(studentsUrl));
  const results = await Promise.all(reqs);
  const statsRes = results[0]; const studentsRes = results[1];

  if (!statsRes.ok) { showError((statsRes.data && statsRes.data.error) || "Failed to load dashboard"); return; }
  renderStats(statsRes.data, role);
  renderCharts(statsRes.data);
    if (studentsRes && studentsRes.ok) {
    // Save the master list ONLY once when the page loads
    if (role === "faculty") window.facultyStudentsData = studentsRes.data || [];
    renderStudents(studentsRes.data || [], role);
  }
}

function renderStats(stats, role) {
  const grid = document.getElementById("statsGrid");
  if (!grid) return;
  const cards = [];
  if (role === "admin") {
    cards.push(
      ["Total Students", stats.total_students], ["Internal Faculty", stats.total_internal_faculty], ["External Faculty", stats.total_external_faculty],
      ["Internal Allocations", stats.internal_allocations], ["External Allocations", stats.external_allocations],
      ["Without Internal", stats.students_without_internal], ["Without External", stats.students_without_external],
      ["Pending Internal", stats.pending_internal_marks], ["Pending External", stats.pending_external_marks],
      ["Both Submitted", stats.both_submitted], ["Approved", stats.approved_evaluations], ["Locked", stats.locked_evaluations]
    );
  } else if (role === "faculty") {
    cards.push(
      ["Category", stats.category], ["Allocated", stats.total_allocated], ["Submitted", stats.marks_submitted],
      ["Drafts", stats.draft_records], ["Returned", stats.returned_records], ["Capacity", stats.max_capacity]
    );
  } else {
    cards.push(
      ["Total Students", stats.total_students], ["Internal Faculty", stats.internal_faculty],
      ["External Faculty", stats.external_faculty], ["Approved", stats.approved], ["Locked", stats.locked]
    );
  }
  grid.innerHTML = cards.map(function (pair) {
    return '<div class="stat-card"><div class="stat-label">' + escapeHtml(pair[0]) + '</div><div class="stat-value">' + escapeHtml(pair[1] == null ? "0" : pair[1]) + '</div></div>';
  }).join("");
}

window.facultyStudentsData = []; // Store globally for filtering

function renderStudents(list, role) {

  
  const tbody = document.querySelector("#studentsTable tbody");
  if (!tbody) return;
  if (!list.length) { tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#6b7a90">No records</td></tr>'; return; }
  
  tbody.innerHTML = list.map(function (s) {
    const statusClass = (s.status || "PENDING").toLowerCase().replace(/\s+/g, "-");
    const statusPill = '<span class="status-pill status-' + statusClass + '">' + escapeHtml(s.status || "PENDING") + '</span>';
    
    if (role === "faculty") {
      let actionBtn = `<button class="btn-primary" style="padding:4px 8px; font-size:12px;" onclick="openMarksModal(${s.student_id}, '${escapeHtml(s.student_name)}', '${s.marks_value}', '${s.status}', '${escapeHtml(s.returned_reason || '')}')">Enter Marks</button>`;
      if (s.status === "APPROVED" || s.status === "LOCKED") {
          actionBtn = `<span class="muted">Locked</span>`;
      }
      return `<tr>
        <td>${escapeHtml(s.enrollment_no)}</td>
        <td>${escapeHtml(s.student_name)}</td>
        <td>${escapeHtml(s.programme || "—")}</td>
        <td>${s.marks_value == null ? "—" : s.marks_value}</td>
        <td>${statusPill}</td>
        <td>${actionBtn}</td>
      </tr>`;
    }
    return `<tr>
      <td>${escapeHtml(s.enrollment_no)}</td>
      <td>${escapeHtml(s.student_name)}</td>
      <td>${escapeHtml(s.programme || "—")}</td>
      <td>${escapeHtml(s.upc || "—")}</td>
      <td>${statusPill}</td>
    </tr>`;
  }).join("");
}

function filterTable(type, btnElement) {
  if (btnElement) {
    document.querySelectorAll('.sidebar a').forEach(a => a.classList.remove('active'));
    btnElement.classList.add('active');
  }

  let filtered = window.facultyStudentsData;
  if (type === 'pending') filtered = window.facultyStudentsData.filter(s => s.status === 'PENDING' || s.status === 'DRAFT');
  else if (type === 'draft') filtered = window.facultyStudentsData.filter(s => s.status === 'DRAFT');
  else if (type === 'returned') filtered = window.facultyStudentsData.filter(s => s.status === 'RETURNED');
  else if (type === 'submitted') filtered = window.facultyStudentsData.filter(s => s.status === 'SUBMITTED' || s.status === 'APPROVED' || s.status === 'LOCKED');

  renderStudents(filtered, "faculty");
}

function renderCharts(stats) {
  if (document.getElementById("chartsSection")) {
    document.getElementById("chartsSection").style.display = "block";
  }

  // 1. Pie Chart: Approved vs Pending
  const ctx1 = document.getElementById('statusChart');
  if (!ctx1) return;
  new Chart(ctx1, {
    type: 'doughnut',
    data: {
      labels: ['Approved/Locked', 'Pending Evaluation'],
      datasets: [{
        data: [stats.approved_evaluations + stats.locked_evaluations, stats.pending_internal_marks + stats.pending_external_marks],
        backgroundColor: ['#10B981', '#F59E0B'],
        borderWidth: 0
      }]
    },
    options: { plugins: { title: { display: true, text: 'Overall Status', font: {size: 16} } } }
  });

  // 2. Bar Chart: Submissions
  const ctx2 = document.getElementById('pendingChart');
  new Chart(ctx2, {
    type: 'bar',
    data: {
      labels: ['Internal Marks', 'External Marks', 'Both Submitted'],
      datasets: [{
        label: 'Number of Students',
        data: [
          stats.total_students - stats.pending_internal_marks, 
          stats.total_students - stats.pending_external_marks, 
          stats.both_submitted
        ],
        backgroundColor: ['#3B82F6', '#6366F1', '#10B981'],
        borderRadius: 6
      }]
    },
    options: { 
      plugins: { title: { display: true, text: 'Submission Progress', font: {size: 16} } },
      scales: { y: { beginAtZero: true } }
    }
  });
}