const form = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const messages = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");
const welcomeCopy = document.querySelector("#welcome-copy");
const sendButton = document.querySelector("#send-button");
const connectionStatus = document.querySelector("#connection-status");
const newChatButton = document.querySelector("#new-chat");
const STORAGE_KEY = "pybot.chat.v1";
const isLocalPage = ["localhost", "127.0.0.1", "::1"].includes(window.location.hostname);
const API_ORIGIN =
  window.location.port === "8000"
    ? window.location.origin
    : isLocalPage
      ? "http://127.0.0.1:8000"
      : null;
let isSending = false;
let botName = "PyBot";

function scrollToLatest() {
  const conversation = document.querySelector("#conversation");
  conversation.scrollTop = conversation.scrollHeight;
}

function addMessage(text, sender) {
  welcome.hidden = true;

  const message = document.createElement("article");
  message.className = `message ${sender}`;

  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = sender === "user" ? "Y" : "✦";

  const content = document.createElement("div");
  content.className = "message-content";

  const label = document.createElement("span");
  label.className = "message-label";
  label.textContent = sender === "user" ? "You" : botName;

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.textContent = text;

  content.append(label, bubble);
  message.append(avatar, content);
  messages.append(message);
  saveConversation();
  scrollToLatest();
  return message;
}

function saveConversation() {
  const transcript = [...messages.querySelectorAll(".message:not(.typing)")].map((message) => ({
    sender: message.classList.contains("user") ? "user" : "assistant",
    text: message.querySelector(".message-bubble").textContent,
  }));

  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(transcript));
  } catch (error) {
    console.error("Could not save the PyBot conversation.", error);
    connectionStatus.textContent = "Chat not saved";
  }
}

function restoreConversation() {
  let transcript;
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === null) return;
    transcript = JSON.parse(saved);
  } catch (error) {
    console.error("Could not restore the saved PyBot conversation.", error);
    connectionStatus.textContent = "Saved chat unavailable";
    return;
  }

  if (
    !Array.isArray(transcript) ||
    transcript.some(
      (message) =>
        !message ||
        !["user", "assistant"].includes(message.sender) ||
        typeof message.text !== "string",
    )
  ) {
    console.error("The saved PyBot conversation has an invalid format.");
    connectionStatus.textContent = "Saved chat unavailable";
    return;
  }

  transcript.forEach(({ text, sender }) => addMessage(text, sender));
  if (transcript.length) connectionStatus.textContent = "Saved locally";
}

function addTypingIndicator() {
  const message = document.createElement("article");
  message.className = "message assistant typing";
  message.setAttribute("aria-label", `${botName} is typing`);

  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = "✦";

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.innerHTML = '<span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span>';

  message.append(avatar, bubble);
  messages.append(message);
  scrollToLatest();
  return message;
}

function resizeInput() {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 125)}px`;
}

function updateSendButton() {
  sendButton.disabled = isSending || !input.value.trim();
}

async function sendMessage(text) {
  if (isSending || !text.trim()) return;

  if (!API_ORIGIN) {
    addMessage(text, "user");
    addMessage(
      "This site is deployed as static files and has no Python backend configured. Host the Python API separately to enable chat here.",
      "assistant",
    );
    connectionStatus.textContent = "Python backend not configured";
    return;
  }

  isSending = true;
  input.value = "";
  resizeInput();
  updateSendButton();
  addMessage(text, "user");
  const typing = addTypingIndicator();
  connectionStatus.textContent = "Thinking";

  try {
    const response = await fetch(`${API_ORIGIN}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The message could not be sent.");

    botName = result.name || botName;
    typing.remove();
    addMessage(result.reply, "assistant");
    connectionStatus.textContent = result.is_exit ? "Session ended" : "Local session";
  } catch (error) {
    typing.remove();
    addMessage(
      `I couldn't reach the Python chatbot at ${API_ORIGIN}. ${error.message} Start it with "python server.py" from the external modules folder.`,
      "assistant",
    );
    connectionStatus.textContent = "Connection issue";
  } finally {
    isSending = false;
    updateSendButton();
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(input.value.trim());
});

input.addEventListener("input", () => {
  resizeInput();
  updateSendButton();
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt));
});

newChatButton.addEventListener("click", () => {
  messages.replaceChildren();
  welcome.hidden = false;
  let cleared = true;
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch (error) {
    console.error("Could not clear the saved PyBot conversation.", error);
    cleared = false;
    connectionStatus.textContent = "Chat not cleared";
  }
  if (cleared) connectionStatus.textContent = "Local session";
  input.value = "";
  resizeInput();
  updateSendButton();
  input.focus();
});

document.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    newChatButton.click();
  }
});

restoreConversation();

if (API_ORIGIN) {
  fetch(`${API_ORIGIN}/api/hello`)
    .then((response) => {
      if (!response.ok) throw new Error("The local chatbot server is unavailable.");
      return response.json();
    })
    .then((result) => {
      botName = result.name || botName;
      welcomeCopy.textContent = `${result.greeting} Ask me about code, concepts, or a tricky problem you’re working through.`;
    })
    .catch(() => {
      connectionStatus.textContent = "Start Python server.py";
    });
} else {
  connectionStatus.textContent = "Python backend not configured";
}
