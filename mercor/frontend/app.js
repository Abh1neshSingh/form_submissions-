async function fetchCandidates() {
  const res = await fetch("/api/candidates");
  return res.json();
}

async function rankTop(skills) {
  const q = encodeURIComponent(skills);
  const res = await fetch(`/api/rank?required_skills=${q}&top_k=5`);
  return res.json();
}

function renderList(list, containerId, showSelect=true) {
  const container = document.getElementById(containerId);
  container.innerHTML = "";
  list.forEach(item => {
    const c = document.createElement("div");
    c.className = "card";
    const name = item.name || (item.candidate && item.candidate.name) || "No name";
    const skills = (item.skills && item.skills.join(", ")) || (item.candidate && item.candidate.skills && item.candidate.skills.join(", ")) || "";
    const years = item.years_experience || (item.candidate && item.candidate.years_experience) || "";
    c.innerHTML = `<div class="meta"><strong>${name}</strong><div>${skills}</div><div>${years ? years + " yrs" : ""}</div></div>`;
    if (showSelect) {
      const btn = document.createElement("button");
      btn.textContent = "Select";
      btn.onclick = () => addToShortlist(item);
      c.appendChild(btn);
    }
    container.appendChild(c);
  });
}

let ALL = [];
let SHORT = [];

function addToShortlist(item) {
  if (SHORT.length >= 5) { alert("Shortlist max 5"); return; }
  const candidate = item.candidate || item;
  if (SHORT.find(s=>s.id===candidate.id)) return;
  SHORT.push(candidate);
  updateShortlist();
}

function updateShortlist() {
  renderList(SHORT, "shortlist", false);
}

document.getElementById("loadBtn").onclick = async () => {
  ALL = await fetchCandidates();
  document.getElementById("counts").innerText = `Loaded ${ALL.length} candidates`;
  renderList(ALL, "candidates", true);
};

document.getElementById("rankBtn").onclick = async () => {
  const skills = document.getElementById("skills").value;
  const top = await rankTop(skills);
  renderList(top, "candidates", true);
};

document.getElementById("saveBtn").onclick = async () => {
  const res = await fetch("/api/select", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({selected: SHORT})
  });
  const data = await res.json();
  document.getElementById("message").innerText = `Saved ${data.selected_count} items`;
};
