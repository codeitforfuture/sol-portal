async function initReviewPage() {
  const user = guard(["TIC"]);
  if (!user) return;
  document.getElementById("userName").textContent = user.full_name;
  loadReviews();
}

async function loadReviews() {
  const res = await apiFetch("/admin/reviews");
  if (!res.ok) return;

  const tbody = document.querySelector("#reviewTable tbody");
  tbody.innerHTML = res.data.map(s => {
    let actions = "";
    
    if (s.overall_status === "Submitted") {
      actions = `<button class="btn-primary" style="padding:4px 8px; font-size:12px; background:var(--success);" onclick="processAction(${s.student_id}, 'APPROVE')">Approve</button>`;
    } else if (s.overall_status === "Returned") {
      actions = `<span class="muted">Awaiting Faculty</span>`;
    } else if (s.overall_status === "Locked") {
      actions = `<button class="btn-primary" style="padding:4px 8px; font-size:12px; background:var(--danger);" onclick="openReturnModal(${s.student_id})">Reopen</button>`;
    } else {
      actions = `<span class="muted">Pending</span>`;
    }
    
    // Show return buttons next to marks if they are submitted and not locked
    const intStatus = s.internal_status === "SUBMITTED" ? `<button class="btn-primary" style="padding:2px 6px; font-size:10px; background:var(--warning); margin-left:5px;" onclick="openReturnModal(${s.student_id}, 'RETURN_INTERNAL')">Return</button>` : "";
    const extStatus = s.external_status === "SUBMITTED" ? `<button class="btn-primary" style="padding:2px 6px; font-size:10px; background:var(--warning); margin-left:5px;" onclick="openReturnModal(${s.student_id}, 'RETURN_EXTERNAL')">Return</button>` : "";

    return `
      <tr>
        <td>${s.enrollment_no}</td>
        <td><strong>${s.student_name}</strong></td>
        <td>${s.internal_marks !== null ? s.internal_marks : "—"} ${intStatus}</td>
        <td>${s.external_marks !== null ? s.external_marks : "—"} ${extStatus}</td>
        <td><strong>${s.total !== null ? s.total : "—"}</strong></td>
        <td><span class="status-pill status-${s.overall_status.toLowerCase().replace(/\s/g,'-')}">${s.overall_status}</span></td>
        <td>${actions}</td>
      </tr>
    `;
  }).join("");
}

async function processAction(studentId, action, reason = "") {
  const res = await apiFetch(`/admin/review/${studentId}`, {
    method: "POST",
    body: { action: action, reason: reason }
  });
  
  if (res.ok) {
    loadReviews();
  } else {
    alert(res.data.error || "Action failed");
  }
}

function openReturnModal(studentId, actionType = "REOPEN_INTERNAL") {
  const reason = prompt("Enter reason for this action (required):");
  if (reason && reason.trim() !== "") {
    processAction(studentId, actionType, reason);
  }
}