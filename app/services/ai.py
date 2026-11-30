"""AI assistant for BloodLink.

The assistant works offline with a deterministic, safety-first answer engine,
so the chat widget is useful without any API key. When ``AI_API_KEY`` is set, a
real language model is used instead and the local engine remains as a fallback.

The assistant never receives donor phone numbers, emails, addresses or patient
details, and its answers never include them.
"""

import json
import re
import urllib.error
import urllib.request

from flask import current_app

MAX_MESSAGE_LENGTH = 500

_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        ("emergency", "ambulance", "urgent now", "immediately", "avalotime"),
        "If it is a medical emergency, call the nearest hospital or ambulance "
        "immediately — BloodLink is only a matching service. For an urgent blood "
        "need, post a request at /requests/new and mark it as urgent.",
    ),
    (
        ("need blood", "need a donor", "request blood", "blood request", "blood venum", "blood theva"),
        "To request blood, sign in and open /requests/new. Add the patient's blood "
        "group, city, hospital and the date you need it by. You will see compatible "
        "donors on the request page; their phone number is only revealed after you "
        "accept their offer.",
    ),
    (
        ("donate", "donor", "register", "sign up", "join", "donor agalam"),
        "Sign up at /auth/register and enable 'Available to donate'. Add your blood "
        "group, city and date of birth so we can match you. You can then browse "
        "open requests at /requests and offer help.",
    ),
    (
        ("eligib", "can i donate", "age", "weight", "pregnan", "fit", "cool", "90 day", "3 month"),
        "General guidance: donors are usually 18–65 years old, weigh at least "
        "45 kg, and wait about 90 days between donations. Pregnancy, illness or "
        "low haemoglobin may temporarily prevent donation. Final screening is "
        "always done by the hospital or licensed blood bank.",
    ),
    (
        ("privacy", "phone", "contact", "personal", "number", "privacy", "mask"),
        "Contact details are protected. Only the requester sees a donor's phone "
        "number, and only after the donor's offer is accepted. Donors never see "
        "the requester's number directly inside BloodLink.",
    ),
    (
        ("sms", "whatsapp", "message", "remind", "notify", "alert"),
        "Admins can send SMS or WhatsApp reminders from Admin → AI Reminders. "
        "The message goes only to compatible, available donors and never includes "
        "the requester's phone number. Without Twilio keys the messages are shown "
        "in preview mode instead of being sent.",
    ),
    (
        ("login", "password", "forgot", "sign in"),
        "Sign in at /auth/login with your email and password. If you forgot your "
        "password, use /auth/forgot to reset it. If your account is suspended, "
        "contact an administrator.",
    ),
    (
        ("match", "compatible", "how does", "work", "search"),
        "BloodLink uses the standard ABO/Rh compatibility table, then ranks donors "
        "by city, distance, availability and eligibility. Open /donors to find "
        "donors or /requests to help with an active request.",
    ),
)

_GENERIC = (
    "I can help with: donating blood, posting a blood request, donor eligibility, "
    "how matching works, privacy, reminders, and login help. What would you like "
    "to do? For an emergency, contact a hospital or ambulance right away."
)

_SUGGESTIONS = [
    "How do I donate blood?",
    "I need blood urgently",
    "Who can donate?",
    "How is my phone number protected?",
    "How do reminders work?",
]


def _local_answer(message: str) -> str:
    text = message.lower()
    for keywords, answer in _RULES:
        if any(keyword in text for keyword in keywords):
            return answer
    return _GENERIC


def _system_prompt() -> str:
    return (
        "You are the BloodLink assistant, a concise and friendly guide for a "
        "blood donor matching website. Answer in the user's language (Tamil "
        "transliteration is fine). Give practical steps using only these pages: "
        "/auth/register, /auth/login, /auth/forgot, /requests/new, /requests, "
        "/donors, /profile, /notifications. Never invent or reveal phone "
        "numbers, emails, addresses, patient names or account details. State "
        "that BloodLink is not a hospital and emergencies need a hospital or "
        "ambulance. Keep the answer under 120 words."
    )


def _call_model(message: str) -> str | None:
    """Call the configured provider, returning ``None`` on any failure."""
    config = current_app.config
    key = config.get("AI_API_KEY")
    if not key:
        return None

    provider = (config.get("AI_PROVIDER") or "gemini").strip().lower()
    if provider == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        model = config.get("AI_MODEL") or "gpt-4o-mini"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": _system_prompt()},
                {"role": "user", "content": message},
            ],
            "max_tokens": 250,
        }
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
    else:
        model = config.get("AI_MODEL") or "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = {
            "system_instruction": {"parts": [{"text": _system_prompt()}]},
            "contents": [{"parts": [{"text": message}]}],
            "generationConfig": {"maxOutputTokens": 250},
        }
        headers = {"Content-Type": "application/json"}

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
        if provider == "openai":
            return data["choices"][0]["message"]["content"].strip()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TypeError):
        current_app.logger.warning("AI provider unavailable; using local answers.")
        return None


def ask(message: str) -> dict:
    """Return an assistant reply for ``message``.

    ``mode`` tells the UI whether a live model or the built-in engine answered.
    """
    message = re.sub(r"\s+", " ", (message or "").strip())
    if not message:
        return {"answer": _GENERIC, "mode": "local", "suggestions": _SUGGESTIONS}
    if len(message) > MAX_MESSAGE_LENGTH:
        message = message[:MAX_MESSAGE_LENGTH]

    answer = _call_model(message)
    mode = "ai" if answer else "local"
    return {
        "answer": answer or _local_answer(message),
        "mode": mode,
        "suggestions": _SUGGESTIONS[:3],
    }


def compose_reminder(details: dict) -> str | None:
    """Optional AI phrasing for a reminder; ``None`` means use the template."""
    if not current_app.config.get("AI_API_KEY"):
        return None
    prompt = (
        "Write a short, friendly SMS reminding a blood donor about a compatible "
        "request. Include the blood group, city, hospital and the link "
        f"{details['link']}. Do not include phone numbers or patient names. "
        "Add 'Reply STOP to opt out.' Keep it under 40 words."
    )
    answer = _call_model(prompt)
    return answer or None
