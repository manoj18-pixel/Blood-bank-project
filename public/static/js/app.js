/* BloodLink progressive enhancements */

function initAiChat() {
  var widget = document.querySelector("[data-ai-chat]");
  if (!widget) return;

  var panel = widget.querySelector("[data-ai-panel]");
  var log = widget.querySelector("[data-ai-log]");
  var form = widget.querySelector("[data-ai-form]");
  var input = widget.querySelector("[data-ai-input]");
  var mode = widget.querySelector("[data-ai-mode]");
  var tokenMeta = document.querySelector('meta[name="csrf-token"]');
  var voiceButton = widget.querySelector("[data-ai-voice]");
  var micButton = widget.querySelector("[data-ai-mic]");
  var busy = false;
  var voiceOn = false;
  var recognition = null;

  function tamilVoice() {
    if (!("speechSynthesis" in window)) return null;
    var voices = window.speechSynthesis.getVoices() || [];
    return voices.filter(function (voice) {
      return (voice.lang || "").toLowerCase().indexOf("ta") === 0;
    })[0] || null;
  }

  function speak(text) {
    if (!voiceOn || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    var utterance = new SpeechSynthesisUtterance(String(text).replace(/[✦*]/g, " ").trim());
    utterance.lang = "ta-IN";
    utterance.rate = 0.95;
    utterance.pitch = 1;
    var chosen = tamilVoice();
    if (chosen) utterance.voice = chosen;
    utterance.onstart = function () { voiceButton.classList.add("speaking"); };
    utterance.onend = function () { voiceButton.classList.remove("speaking"); };
    utterance.onerror = function () { voiceButton.classList.remove("speaking"); };
    window.speechSynthesis.speak(utterance);
  }

  if (voiceButton) {
    voiceButton.addEventListener("click", function () {
      voiceOn = !voiceOn;
      voiceButton.setAttribute("aria-pressed", voiceOn ? "true" : "false");
      voiceButton.classList.toggle("active", voiceOn);
      if (!voiceOn) {
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
        if (voiceButton) voiceButton.classList.remove("speaking");
      } else if ("speechSynthesis" in window) {
        window.speechSynthesis.resume();
      }
    });
  }

  var SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (micButton && SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.lang = "ta-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onresult = function (event) {
      input.value = event.results[0][0].transcript;
      form.requestSubmit();
    };
    recognition.onerror = function () {
      micButton.classList.remove("listening");
      mode.textContent = "Mic unavailable";
    };
    recognition.onend = function () { micButton.classList.remove("listening"); };
    micButton.addEventListener("click", function () {
      micButton.classList.add("listening");
      try { recognition.start(); }
      catch (error) { micButton.classList.remove("listening"); }
    });
  } else if (micButton) {
    micButton.hidden = true;
  }

  function append(text, who) {
    var bubble = document.createElement("div");
    bubble.className = "ai-msg ai-msg-" + who;
    bubble.textContent = text;
    log.appendChild(bubble);
    log.scrollTop = log.scrollHeight;
  }

  widget.querySelectorAll("[data-ai-toggle]").forEach(function (button) {
    button.addEventListener("click", function () {
      var open = panel.hasAttribute("hidden");
      if (open) {
        panel.removeAttribute("hidden");
        input.focus();
      } else {
        panel.setAttribute("hidden", "");
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
        if (voiceButton) voiceButton.classList.remove("speaking");
      }
      widget.querySelectorAll("[data-ai-toggle]").forEach(function (b) {
        b.setAttribute("aria-expanded", open ? "true" : "false");
      });
    });
  });

  widget.querySelectorAll("[data-ai-prompt]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      input.value = chip.getAttribute("data-ai-prompt");
      form.requestSubmit();
    });
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var message = input.value.trim();
    if (!message || busy) return;

    append(message, "user");
    input.value = "";
    busy = true;
    mode.textContent = "Thinking…";
    mode.classList.add("is-thinking");

    var thinking = document.createElement("div");
    thinking.className = "ai-thinking";
    thinking.setAttribute("data-ai-thinking", "");
    thinking.setAttribute("aria-label", "Assistant is thinking");
    for (var i = 0; i < 3; i += 1) {
      thinking.appendChild(document.createElement("span"));
    }
    log.appendChild(thinking);
    log.scrollTop = log.scrollHeight;

    fetch("/ai/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": tokenMeta ? tokenMeta.content : ""
      },
      body: JSON.stringify({ message: message })
    })
      .then(function (response) { return response.json().then(function (data) { return { ok: response.ok, data: data }; }); })
      .then(function (result) {
        if (thinking.parentNode) thinking.remove();
        if (!result.ok || !result.data.answer) {
          append(result.data.error || "Sorry, please try again.", "bot");
        } else {
          append(result.data.answer, "bot");
          mode.textContent = result.data.mode === "ai" ? "AI assistant online" : "Offline helper online";
          speak(result.data.answer);
        }
      })
      .catch(function () {
        if (thinking.parentNode) thinking.remove();
        append("Connection error. Please try again.", "bot");
      })
      .finally(function () {
        busy = false;
        mode.classList.remove("is-thinking");
        mode.textContent = "Ready to help";
      });
  });
}

document.addEventListener("DOMContentLoaded", function () {
  initAiChat();

  // Mobile navigation
  var toggle = document.querySelector("[data-nav-toggle]");
  var nav = document.getElementById("primary-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // Dismiss flash messages
  document.querySelectorAll("[data-dismiss]").forEach(function (button) {
    button.addEventListener("click", function () {
      var flash = button.closest(".flash");
      if (flash) flash.remove();
    });
  });

  // Auto-dismiss info/success flashes
  window.setTimeout(function () {
    document.querySelectorAll(".flash-success, .flash-info").forEach(function (flash) {
      flash.style.transition = "opacity .35s ease";
      flash.style.opacity = "0";
      window.setTimeout(function () { flash.remove(); }, 400);
    });
  }, 7000);

  // Confirmation for destructive actions
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) event.preventDefault();
    });
  });

  // Show / hide password controls
  document.querySelectorAll('input[type="password"]').forEach(function (input) {
    if (input.closest(".password-wrap")) return;
    var wrap = document.createElement("div");
    wrap.className = "password-wrap";
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);

    var button = document.createElement("button");
    button.type = "button";
    button.className = "password-toggle";
    button.textContent = "Show";
    button.setAttribute("aria-label", "Show password");
    wrap.appendChild(button);

    button.addEventListener("click", function () {
      var showing = input.getAttribute("type") === "text";
      input.setAttribute("type", showing ? "password" : "text");
      button.textContent = showing ? "Show" : "Hide";
      button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
    });
  });

  // Auto-submit filter forms
  document.querySelectorAll("form[data-auto-submit]").forEach(function (form) {
    form.querySelectorAll("select, input[type='checkbox']").forEach(function (element) {
      element.addEventListener("change", function () { form.requestSubmit(); });
    });
  });

  // Countdown labels for request cards
  document.querySelectorAll("[data-needed-by]").forEach(function (element) {
    var target = new Date(element.getAttribute("data-needed-by"));
    if (isNaN(target.getTime())) return;
    var diff = target.getTime() - Date.now();
    if (diff <= 0) {
      element.textContent = "Needed by has passed";
      return;
    }
    var hours = Math.floor(diff / 3600000);
    var days = Math.floor(hours / 24);
    element.textContent = days > 0 ? "in " + days + "d " + (hours % 24) + "h" : "in " + hours + "h";
  });
});
