let currentImportRows = [];

async function initStudentsPage() {
  const user = guard(["TIC"]);
  if (!user) return;
  document.getElementById("userName").textContent = user.full_name;
  loadStudents();
}

async function loadStudents() {
  const res = await apiFetch("/admin/students");
  if (!res.ok) return;
  const tbody = document.querySelector("#studentsTable tbody");
  tbody.innerHTML = res.data.map(s => `
    <tr>
      <td>${s.enrollment_no}</td>
      <td>${s.student_name}</td>
      <td>${s.programme || "—"}</td>
      <td>${s.upc || "—"}</td>
      <td><span class="status-pill status-${s.status.toLowerCase().replace(/\s/g,'-')}">${s.status}</span></td>
    </tr>
  `).join("");
}

function openAddModal() { document.getElementById('addModal').classList.add('active'); }
function closeModal(id) { document.getElementById(id).classList.remove('active'); }

async function submitStudent(e) {
  e.preventDefault();
  const body = {
    student_name: document.getElementById("addName").value,
    enrollment_no: document.getElementById("addEnrollment").value,
    sol_roll_no: document.getElementById("addRoll").value,
    programme_code: document.getElementById("addProg").value,
    upc: document.getElementById("addUpc").value,
    subject_name: document.getElementById("addSubject").value
  };
  const res = await apiFetch("/admin/students", { method: "POST", body });
  if (res.ok) {
    closeModal('addModal');
    document.getElementById('addStudentForm').reset();
    loadStudents();
  } else {
    alert(res.data.error || "Failed to add student");
  }
}

async function downloadTemplate() {
  try {
    const token = getToken();
    // Fetch the file with the token in the header
    const res = await fetch(window.API_BASE + "/admin/students/template", {
      headers: { "Authorization": "Bearer " + token }
    });

    if (!res.ok) {
      const data = await res.json();
      alert(data.error || data.msg || "Failed to download template");
      return;
    }

    // Convert the response to a file blob and trigger download
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.style.display = "none";
    a.href = url;
    a.download = "student_import_template.xlsx";
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    a.remove();
  } catch (err) {
    alert("Error downloading file: " + err.message);
  }
}
async function handleExcelUpload(e) {
  const file = e.target.files[0];
  if (!file) return;
  
  const formData = new FormData();
  formData.append("file", file);
  
  // Note: We don't use apiFetch here because it sets Content-Type to JSON
  const res = await fetch(window.API_BASE + "/admin/students/import-preview", {
    method: "POST",
    headers: { "Authorization": "Bearer " + getToken() },
    body: formData
  });
  
  const data = await res.json();
  if (!res.ok) {
    alert(data.error || "Upload failed");
    return;
  }
  
  currentImportRows = data.rows;
  const tbody = document.querySelector("#previewTable tbody");
  tbody.innerHTML = data.rows.map(r => `
    <tr style="background: ${r.is_valid ? '#fff' : '#fee2e2'};">
      <td>${r.row}</td>
      <td>${r.name}</td>
      <td>${r.enrollment_no}</td>
      <td>${r.programme_code}</td>
      <td>${r.is_valid ? '<span style="color:green">Ready</span>' : '<span style="color:red">' + r.errors.join(', ') + '</span>'}</td>
    </tr>
  `).join("");
  
  document.getElementById('previewModal').classList.add('active');
  e.target.value = ""; // Reset input
}

async function confirmImport() {
  const validRows = currentImportRows.filter(r => r.is_valid);
  if (validRows.length === 0) {
    alert("No valid rows to import.");
    return;
  }
  
  document.getElementById("confirmImportBtn").disabled = true;
  document.getElementById("confirmImportBtn").textContent = "Importing...";
  
  const res = await apiFetch("/admin/students/import-commit", {
    method: "POST",
    body: { rows: currentImportRows }
  });
  
  document.getElementById("confirmImportBtn").disabled = false;
  document.getElementById("confirmImportBtn").textContent = "Confirm Import";
  
  if (res.ok) {
    alert(res.data.message);
    closeModal('previewModal');
    loadStudents();
  } else {
    alert(res.data.error || "Import failed");
  }
}