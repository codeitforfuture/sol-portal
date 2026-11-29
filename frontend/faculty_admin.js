async function initFacultyPage() {
  const user = guard(["TIC"]);
  if (!user) return;
  document.getElementById("userName").textContent = user.full_name;
  loadFaculty();
}

async function loadFaculty() {
  const res = await apiFetch("/admin/faculty");
  if (!res.ok) return;
  
  const tbody = document.querySelector("#facultyTable tbody");
  tbody.innerHTML = res.data.map(f => {
    const statusClass = f.is_active ? "status-approved" : "status-returned";
    const statusText = f.is_active ? "Active" : "Inactive";
    const btnText = f.is_active ? "Deactivate" : "Activate";
    const btnColor = f.is_active ? "var(--danger)" : "var(--success)";

    return `
      <tr>
        <td><strong>${f.name}</strong></td>
        <td>${f.email}</td>
        <td><span class="status-pill" style="background:#e2e8f0;color:#1e293b">${f.category}</span></td>
        <td>${f.active_allocations} / ${f.max_active_students}</td>
        <td><span class="status-pill ${statusClass}">${statusText}</span></td>
        <td>
          <button onclick="toggleFaculty(${f.faculty_id})" style="background:${btnColor}; color:white; border:none; padding:4px 8px; border-radius:4px; cursor:pointer; font-size:12px;">
            ${btnText}
          </button>
        </td>
      </tr>
    `;
  }).join("");
}

function openFacultyModal() { document.getElementById('facultyModal').classList.add('active'); }
function closeModal(id) { document.getElementById(id).classList.remove('active'); }

async function submitFaculty(e) {
  e.preventDefault();
  const body = {
    name: document.getElementById("facName").value,
    email: document.getElementById("facEmail").value,
    category: document.getElementById("facCategory").value,
    password: document.getElementById("facPassword").value
  };
  
  const res = await apiFetch("/admin/faculty", { method: "POST", body });
  if (res.ok) {
    closeModal('facultyModal');
    document.getElementById('addFacultyForm').reset();
    loadFaculty();
  } else {
    alert(res.data.error || "Failed to register faculty");
  }
}

async function toggleFaculty(facultyId) {
  if (!confirm("Are you sure you want to change this account's status?")) return;
  
  const res = await apiFetch(`/admin/faculty/${facultyId}/toggle`, { method: "PUT" });
  if (res.ok) {
    loadFaculty();
  } else {
    alert(res.data.error || "Failed to update status");
  }
}