// University field pages: the Undergraduate / Graduate / All students chips. filter.js filters the cards; this shows the
// pressed level's count and picks the level to start on (data-start). Without scripts the chips stay hidden and every card shows all its counts.
// Importing filter.js makes sure its click handlers are there first: on French pages it waits for the dictionary.
import "./filter.js";

for (const group of document.querySelectorAll("[data-level-chips]")) {
  const root = group.closest("[data-filter]");
  const counts = [...root.querySelectorAll("[data-level-count]")];
  const press = (value) => group.querySelector(`button[data-value="${value}"]`)?.click();
  group.addEventListener("click", (e) => {
    const value = e.target.closest("button[data-value]")?.dataset.value;
    if (value === undefined) return;
    for (const c of counts) c.hidden = value !== "" && c.dataset.levelCount !== value;
  });
  // a shortlist link opens one university's card (#id), which the starting level may leave out
  const linked = () => {
    const card = location.hash && document.getElementById(location.hash.slice(1));
    return card && card.matches("[data-filter-tags]") && root.contains(card) ? card : null;
  };
  const card = linked();
  if (!card || card.dataset.filterTags.split(" ").includes(group.dataset.start)) press(group.dataset.start);
  card?.scrollIntoView();
  addEventListener("hashchange", () => {
    const next = linked();
    if (next?.hidden) press("");
    next?.scrollIntoView();
  });
}
