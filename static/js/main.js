document.addEventListener("DOMContentLoaded", () => {
  const eventSearch = document.getElementById("eventSearch");
  const cards = [...document.querySelectorAll(".event-card")];
  const noResults = document.getElementById("noResults");
  if (eventSearch) {
    eventSearch.addEventListener("input", () => {
      const q = eventSearch.value.toLowerCase().trim();
      let visible = 0;
      cards.forEach(card => {
        const match = card.dataset.search.includes(q);
        card.hidden = !match;
        if (match) visible++;
      });
      if (noResults) noResults.hidden = visible !== 0;
    });
  }
  const registrationSearch = document.getElementById("registrationSearch");
  const rows = [...document.querySelectorAll("#registrationsTable tbody tr")];
  if (registrationSearch) {
    registrationSearch.addEventListener("input", () => {
      const q = registrationSearch.value.toLowerCase();
      rows.forEach(row => row.hidden = !row.innerText.toLowerCase().includes(q));
    });
  }
});
