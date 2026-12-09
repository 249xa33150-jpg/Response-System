// Small frontend helper: prevent accidental double-clicks on form submit buttons.
document.querySelectorAll("form").forEach(function(form) {
  form.addEventListener("submit", function() {
    const button = form.querySelector('button[type="submit"], button:not([type])');
    if (button && !form.hasAttribute("onsubmit")) {
      button.disabled = true;
      button.textContent = "Please wait...";
    }
  });
});
