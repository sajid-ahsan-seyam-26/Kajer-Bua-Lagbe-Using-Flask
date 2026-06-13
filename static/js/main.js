// =========================================================
// Kajer Bua Lagbe - Simple JavaScript
// Beginner friendly and easy to understand.
// =========================================================

// Mobile menu toggle
const navToggle = document.getElementById("navToggle");
const navLinks = document.getElementById("navLinks");

if (navToggle) {
    navToggle.addEventListener("click", function () {
        navLinks.classList.toggle("show");
    });
}

// Auto hide flash messages after 4 seconds
const alerts = document.querySelectorAll(".alert");
alerts.forEach(function (alert) {
    setTimeout(function () {
        alert.style.opacity = "0";
        alert.style.transform = "translateY(-8px)";
        alert.style.transition = "0.3s ease";
        setTimeout(function () {
            alert.remove();
        }, 350);
    }, 4000);
});

// Set minimum booking date to today
const dateInputs = document.querySelectorAll('input[type="date"]');
const today = new Date().toISOString().split("T")[0];
dateInputs.forEach(function (input) {
    input.setAttribute("min", today);
});

// Instant search for worker cards already visible on search page
const instantSearch = document.getElementById("instantSearch");
const workerCards = document.querySelectorAll(".worker-card");

if (instantSearch) {
    instantSearch.addEventListener("input", function () {
        const searchText = instantSearch.value.toLowerCase();

        workerCards.forEach(function (card) {
            const cardText = card.innerText.toLowerCase();

            if (cardText.includes(searchText)) {
                card.style.display = "block";
            } else {
                card.style.display = "none";
            }
        });
    });
}

// Back to top button
const topBtn = document.getElementById("topBtn");

window.addEventListener("scroll", function () {
    if (window.scrollY > 450) {
        topBtn.classList.add("show");
    } else {
        topBtn.classList.remove("show");
    }
});

if (topBtn) {
    topBtn.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
    });
}

// Simple form loading text for better user experience
const forms = document.querySelectorAll("form");
forms.forEach(function (form) {
    form.addEventListener("submit", function () {
        const button = form.querySelector('button[type="submit"]');
        if (button) {
            button.innerText = "Please wait...";
        }
    });
});
