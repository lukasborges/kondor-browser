const viewer = document.getElementById("viewer");
const viewerImage = viewer.querySelector("img");

function openViewer(event) {
  const link = event.currentTarget;
  event.preventDefault();
  viewerImage.src = link.href;
  viewerImage.alt = link.querySelector("img").alt;
  viewer.showModal();
}

document.querySelectorAll("a.zoom").forEach((link) => link.addEventListener("click", openViewer));
viewer.addEventListener("click", () => viewer.close());
