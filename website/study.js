const chapters = [[0, "Opening"], [38, "Benchmarks"], [51, "Matched frames"], [65, "Input protocols"], [70, "Listen"], [88, "DAVE"], [95, "Attach a WAV"], [128, "Rejections"], [137, "Conflicting sounds"], [177, "Track A"], [189, "Hold WAV fixed"], [203, "Single inputs"], [218, "Pairs"], [242, "Audio retrieval"], [249, "Try it"], [266, "Replay"], [273, "Distractors"], [285, "12 vs 36 s"], [296, "Accuracy"], [310, "Extra loss"], [328, "Quarter"], [339, "Time labels"], [350, "Natural audio"], [360, "Scoring"], [367, "Reordered options"], [383, "Output format"], [391, "Accuracy vs. parsing"], [400, "System choice"], [415, "Split audio"], [429, "Three sound conditions"], [437, "Task scores"], [444, "Weakest task"], [450, "Change the input"], [460, "Conclusion"]];
const video = document.querySelector('video');
const jump = document.querySelector('#jump');
const stamp = n => String(n).padStart(2, '0');
const mainTimes = [0, 70, 88, 137, 242, 328, 360, 400, 460];
const more = document.createElement('button');
more.setAttribute('aria-expanded', 'false');
more.textContent = 'All chapters ↓';

const buttons = chapters.map(([time, title]) => {
  const button = document.createElement('button');
  button.textContent = stamp(Math.floor(time / 60)) + ':' + stamp(time % 60) + ' ' + title;
  button.dataset.t = time;
  button.hidden = !mainTimes.includes(time);
  button.onclick = () => {
    const url = '?start=' + time + '#film39';
    if (location.search + location.hash !== url) history.pushState(null, '', url);
    seek(time);
    video.scrollIntoView({block: 'nearest'});
    video.play().catch(() => video.focus());
  };
  jump.append(button);
  return button;
});
jump.append(more);
more.onclick = () => {
  const expand = more.getAttribute('aria-expanded') === 'false';
  more.setAttribute('aria-expanded', String(expand));
  more.textContent = expand ? 'Fewer chapters ↑' : 'All chapters ↓';
  buttons.forEach((button, i) => button.hidden = !expand && !mainTimes.includes(chapters[i][0]));
  if (expand) buttons[1].focus({preventScroll: true});
};

function seek(time) {
  if (!video.readyState) video.preload = 'auto';
  video.currentTime = time;
}
function route() {
  const url = new URL(location.href);
  const time = url.searchParams.get('start');
  document.querySelector('#legacy').hidden = !/^#(film\d+|palette28|measure2[79]|pairs|stream|turn|conflict|bridge|ear|linked|dave|protocol|settle|continuity|current|drops|tide(-b)?|impact|flow|new|listen|split|old)$/.test(url.hash) || url.hash === '#film39';
  if (url.hash === '#film39' && chapters.some(([t]) => String(t) === time)) { video.pause(); seek(Number(time)); }
}
window.addEventListener('popstate', route);
video.addEventListener('timeupdate', () => {
  const active = chapters.filter(([time]) => time <= video.currentTime).length - 1;
  buttons.forEach((button, i) => {
    if (i === active) button.setAttribute('aria-current', 'time');
    else button.removeAttribute('aria-current');
  });
});
route();
