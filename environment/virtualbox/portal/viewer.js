// Общий просмотр снимков в портале и в отдельной работе 07★.
function mountViewer(root) {
  const viewer = root.querySelector('#viewer');
  const canvas = viewer.querySelector('.canvas');
  const magnify = viewer.querySelector('.magnify');
  magnify.onclick = () => {
    const enlarged = viewer.classList.toggle('enlarged');
    magnify.textContent = enlarged ? 'Вписать в окно' : 'Увеличить';
    canvas.scrollTo(0, 0);
  };
  root.querySelectorAll('.zoom').forEach(button => {
    button.onclick = () => {
      const source = button.querySelector('img');
      const image = viewer.querySelector('img');
      image.src = source.src;
      image.alt = source.alt;
      const size = () => image.style.setProperty('--expanded', Math.round(image.naturalWidth * 1.5) + 'px');
      image.onload = size;
      if (image.complete) size();
      viewer.classList.remove('enlarged');
      magnify.textContent = 'Увеличить';
      viewer.showModal();
      canvas.scrollTo(0, 0);
    };
  });
  viewer.querySelector('.close').onclick = () => viewer.close();
  viewer.onclick = event => { if (event.target === viewer) viewer.close(); };
}
