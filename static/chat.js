const socket = io();

const chatArea = document.getElementById("chat-area");
const form = document.getElementById("msg-form");
const input = document.getElementById("msg-input");
const leaveBtn = document.getElementById("leave-btn");

// Poll elements
const pollForm = document.getElementById("poll-form");
const pollContainer = document.getElementById("poll-container");

function appendMessage(html) {
  const d = document.createElement("div");
  d.innerHTML = html;
  chatArea.appendChild(d);
  chatArea.scrollTop = chatArea.scrollHeight;
}

// Join room
socket.emit("join", { username: USERNAME, room: ROOM });

// status messages
socket.on("status", data => {
  appendMessage(`<div class="poll"><em>${data.time} — ${data.msg}</em></div>`);
});

// incoming messages
socket.on("message", data => {
  appendMessage(`<div><strong>${data.username}</strong> <small>${data.time}</small><div>${escapeHtml(data.msg)}</div></div>`);
});

// send message
form.addEventListener("submit", e => {
  e.preventDefault();
  const msg = input.value.trim();
  if (!msg) return;
  socket.emit("message", { username: USERNAME, room: ROOM, msg });
  input.value = "";
});

// leave
leaveBtn.addEventListener("click", () => {
  socket.emit("leave", { username: USERNAME, room: ROOM });
  window.location = "/";
});

pollForm.addEventListener("submit", e => {
  e.preventDefault();
  const q = document.getElementById("poll-question").value.trim();
  const o1 = document.getElementById("opt1").value.trim();
  const o2 = document.getElementById("opt2").value.trim();
  if (!q || !o1 || !o2) return;
  socket.emit("create_poll", {
    room: ROOM,
    question: q,
    options: [o1, o2]
  });

  pollForm.reset();
});

// Fixed poll voting logic
pollContainer.addEventListener("click", e => {
  if (!e.target.matches("button.vote")) return;
  const btn = e.target;
  const pollId = btn.getAttribute("data-poll");
  const opt = btn.getAttribute("data-opt");
  const pollEl = document.getElementById(pollId);
  if (!pollEl) return;
  if (pollEl.dataset.voted === "true") {
    alert("You already voted in this poll (client-side).");
    return;
  }
  const span = pollEl.querySelector(opt === "1" ? ".count1" : ".count2");
  span.textContent = String(Number(span.textContent) + 1);
  pollEl.dataset.voted = "true";
});

function escapeHtml(str) {
  if (!str) return "";
  return str.replace(/[&<>"']/g, function(m) {
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m];
  });
}

// Updated to display clickable poll options with vote counts
socket.on('new_poll', function(poll) {
    let pollDiv = document.createElement('div');
    const pollId = 'poll-' + Date.now(); // Unique ID for each poll
    pollDiv.classList.add('poll');
    pollDiv.setAttribute('id', pollId);
    pollDiv.innerHTML = `
        <h3>${escapeHtml(poll.question)}</h3>
        <div>
            <button class="vote" data-poll="${pollId}" data-opt="1">${escapeHtml(poll.options[0])}</button>
            <span class="count1">0</span>
        </div>
        <div>
            <button class="vote" data-poll="${pollId}" data-opt="2">${escapeHtml(poll.options[1])}</button>
            <span class="count2">0</span>
        </div>
    `;
    // Changed this from 'polls' to 'poll-container' for correct placement
    document.getElementById('poll-container').appendChild(pollDiv); 
});
