let allFaculty = [];

async function initAllocationPage() {
  const user = guard(["TIC"]);
  if (!user) return;
  document.getElementById("userName").textContent = user.full_name;

  // Fetch faculty list for the dropdowns
  const facRes = await apiFetch("/admin/faculty");
  if (facRes.ok) {
    allFaculty = facRes.data;
  }

  loadAllocations();
}

async function loadAllocations() {
  const res = await apiFetch("/admin/allocations");
  if (!res.ok) return;

  const tbody = document.querySelector("#allocTable tbody");
  tbody.innerHTML = res.data.map(s => {
    return `
      <tr>
        <td>${s.enrollment_no}</td>
        <td><strong>${s.student_name}</strong></td>
        <td>${buildDropdown(s.student_id, "INTERNAL", s.internal_faculty_id)}</td>
        <td>${buildDropdown(s.student_id, "EXTERNAL", s.external_faculty_id)}</td>
      </tr>
    `;
  }).join("");
}

function buildDropdown(studentId, category, selectedFacultyId) {
  // Filter faculty by category
  const options = allFaculty
    .filter(f => f.category === category && f.is_active)
    .map(f => {
      const isSelected = f.faculty_id === selectedFacultyId ? "selected" : "";
      // Show current load in the dropdown
      return `<option value="${f.faculty_id}" ${isSelected}>${f.name} (${f.active_allocations}/${f.max_active_students})</option>`;
    }).join("");

  const emptySelected = !selectedFacultyId ? "selected" : "";

  return `
    <select class="form-control" style="padding:5px; font-size:13px; width: 100%; max-width: 250px;" 
            onchange="handleAllocation(${studentId}, '${category}', this.value)">
      <option value="" ${emptySelected}>-- Unallocated --</option>
      ${options}
    </select>
  `;
}

async function handleAllocation(studentId, category, facultyId) {
  const errorBox = document.getElementById("errorBox");
  errorBox.style.display = "none";

  // Convert empty string to null for backend
  const payload = {
    student_id: studentId,
    category: category,
    faculty_id: facultyId ? parseInt(facultyId) : null
  };

  const res = await apiFetch("/admin/allocate", { method: "POST", body: payload });

  if (!res.ok) {
    // Show capacity error or other issues
    errorBox.style.display = "block";
    errorBox.textContent = res.data.error || "Allocation failed";
    
    // Reload to snap the dropdown back to the original state
    loadAllocations();
    // Refresh faculty counts in background
    const facRes = await apiFetch("/admin/faculty");
    if (facRes.ok) allFaculty = facRes.data;
  } else {
    // Success! Reload to update the counts in the dropdowns
    const facRes = await apiFetch("/admin/faculty");
    if (facRes.ok) allFaculty = facRes.data;
    loadAllocations();
  }
}