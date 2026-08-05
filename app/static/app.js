const notesInput = document.querySelector("#notesInput");
const sampleBtn = document.querySelector("#sampleBtn");
const runBtn = document.querySelector("#runBtn");
const statusBadge = document.querySelector("#statusBadge");
const summaryText = document.querySelector("#summaryText");
const actionItems = document.querySelector("#actionItems");
const emailDraft = document.querySelector("#emailDraft");
const agentLog = document.querySelector("#agentLog");

async function loadSample() {
  const response = await fetch("/api/sample");
  const data = await response.json();
  notesInput.value = data.notes;
}

function setStatus(text) {
  statusBadge.textContent = text;
}

function renderActions(items) {
  actionItems.classList.remove("empty-state");
  actionItems.innerHTML = "";

  if (!items.length) {
    actionItems.classList.add("empty-state");
    actionItems.textContent = "No action items found.";
    return;
  }

  for (const item of items) {
    const priorityClass = item.priority.toLowerCase();
    const card = document.createElement("article");
    card.className = `action-card ${priorityClass}`;
    card.innerHTML = `
      <div class="action-top">
        <p class="action-title"></p>
        <span class="priority"></span>
      </div>
      <p class="meta owner"></p>
      <p class="meta ticket"></p>
      <p class="meta workload"></p>
    `;
    card.querySelector(".action-title").textContent = item.title;
    card.querySelector(".priority").textContent = item.priority;
    card.querySelector(".owner").textContent = `${item.owner} · ${item.owner_profile.role} · due ${item.due_date}`;
    card.querySelector(".ticket").textContent = `Ticket: ${item.ticket.ticket_id}`;
    card.querySelector(".workload").textContent = item.workload_note;
    actionItems.appendChild(card);
  }
}

function renderLog(lines) {
  agentLog.innerHTML = "";
  for (const line of lines) {
    const item = document.createElement("li");
    item.textContent = line;
    agentLog.appendChild(item);
  }
}

async function runAgents() {
  const notes = notesInput.value.trim();
  if (!notes) {
    setStatus("Add notes");
    notesInput.focus();
    return;
  }

  setStatus("Running");
  runBtn.disabled = true;

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes }),
    });
    const data = await response.json();
    summaryText.textContent = data.summary;
    renderActions(data.action_items);
    emailDraft.textContent = data.email_draft.body || "No draft body returned.";
    renderLog(data.agent_log);
    setStatus("Done");
  } catch (error) {
    setStatus("Error");
    summaryText.textContent = error.message;
  } finally {
    runBtn.disabled = false;
  }
}

sampleBtn.addEventListener("click", loadSample);
runBtn.addEventListener("click", runAgents);
loadSample();
