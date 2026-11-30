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
  var busy = false;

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
