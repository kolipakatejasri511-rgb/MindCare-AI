// MindCare AI global interactive helpers

document.addEventListener("DOMContentLoaded", () => {
    // Intensity range live label updater
    document.querySelectorAll("[data-intensity-range]").forEach((rangeEl) => {
        const targetId = rangeEl.getAttribute("data-intensity-range");
        const labelEl = document.getElementById(targetId);
        const updateLabel = () => {
            if (labelEl) {
                labelEl.textContent = `${rangeEl.value} / 5`;
            }
        };
        rangeEl.addEventListener("input", updateLabel);
        updateLabel();
    });

    // Progressive enhancement for AI Wellness Chatbot
    const chatForm = document.getElementById("chatbot-form");
    const chatWindow = document.getElementById("chat-window");
    const chatInput = document.getElementById("chatbot-input");
    const crisisBanner = document.getElementById("crisis-support-banner");

    if (chatWindow) {
        chatWindow.scrollTop = chatWindow.scrollHeight;
    }

    // Quick prompt pills on chatbot page
    document.querySelectorAll("[data-chat-prompt]").forEach((btn) => {
        btn.addEventListener("click", () => {
            if (chatInput) {
                chatInput.value = btn.getAttribute("data-chat-prompt");
                chatInput.focus();
            }
        });
    });

    if (chatForm && chatWindow && chatInput) {
        chatForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const message = chatInput.value.trim();
            if (!message) return;

            const csrfToken = chatForm.querySelector('input[name="csrf_token"]')?.value || "";

            // Append user bubble immediately
            const userDiv = document.createElement("div");
            userDiv.className = "mc-bubble mc-bubble-user mc-fade-in";
            userDiv.textContent = message;
            chatWindow.appendChild(userDiv);
            chatInput.value = "";
            chatWindow.scrollTop = chatWindow.scrollHeight;

            // Typing indicator
            const typingDiv = document.createElement("div");
            typingDiv.className = "mc-bubble mc-bubble-bot text-muted fst-italic";
            typingDiv.textContent = "MindCare AI is reflecting...";
            chatWindow.appendChild(typingDiv);
            chatWindow.scrollTop = chatWindow.scrollHeight;

            try {
                const res = await fetch("/api/chatbot", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrfToken,
                    },
                    body: JSON.stringify({ message }),
                });

                const data = await res.json();
                typingDiv.remove();

                const botDiv = document.createElement("div");
                botDiv.className = data.is_crisis
                    ? "mc-bubble mc-bubble-bot mc-bubble-crisis mc-fade-in"
                    : "mc-bubble mc-bubble-bot mc-fade-in";
                botDiv.textContent = data.reply || "I am here to support you.";
                chatWindow.appendChild(botDiv);

                if (data.is_crisis && crisisBanner) {
                    crisisBanner.classList.remove("d-none");
                }
                chatWindow.scrollTop = chatWindow.scrollHeight;
            } catch (_err) {
                typingDiv.remove();
                chatForm.submit();
            }
        });
    }
});
