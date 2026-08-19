// Simple client-side enhancement: confirm before submitting an RSVP
document.addEventListener("DOMContentLoaded", function () {
    const rsvpForm = document.querySelector('form[action*="/rsvp"]');
    if (rsvpForm) {
        rsvpForm.addEventListener("submit", function (e) {
            const confirmed = confirm("Confirm your RSVP for this event?");
            if (!confirmed) {
                e.preventDefault();
            }
        });
    }
});