/* No third-party connection until a visitor explicitly plays the selected camera. */
(() => {
  'use strict';
  const data = document.getElementById('live-featured-data');
  if (!data) return;
  let pool;
  try { pool = JSON.parse(data.textContent); } catch { return; }
  if (!Array.isArray(pool) || pool.length === 0) return;
  const $ = id => document.getElementById(id);
  const player = $('live-player'), watch = $('live-watch'), close = $('live-close'), nextButton = $('live-next');
  const windowMs = 12 * 60 * 60 * 1000;
  let current, lastSlot, playing = false;
  const select = next => {
    current = next;
    $('live-name').textContent = next.name;
    $('live-location').textContent = next.location;
    $('live-provider').textContent = 'Source: ' + next.provider;
    $('live-source').href = next.source;
    watch.hidden = false;
    nextButton.hidden = pool.length < 2;
  };
  const show = () => {
    if (playing) return; // Do not interrupt a visitor who is already watching.
    const slot = Math.floor(Date.now() / windowMs);
    if (lastSlot === slot && current) return;
    lastSlot = slot;
    select(pool[slot % pool.length]);
  };
  watch.addEventListener('click', () => {
    if (!current || playing || !/^[A-Za-z0-9_-]{11}$/.test(current.video_id)) return;
    const frame = document.createElement('iframe');
    frame.title = 'Live camera: ' + current.name;
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    frame.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
    frame.allowFullscreen = true;
    frame.src = 'https://www.youtube-nocookie.com/embed/' + current.video_id + '?autoplay=1&mute=1&playsinline=1&rel=0';
    player.replaceChildren(frame);
    player.hidden = false;
    playing = true;
    watch.hidden = true;
    close.hidden = false;
    close.focus();
  });
  close.addEventListener('click', () => {
    player.replaceChildren();
    player.hidden = true;
    close.hidden = true;
    playing = false;
    show();
    watch.hidden = false;
    watch.focus();
  });
  nextButton.addEventListener('click', () => {
    player.replaceChildren();
    player.hidden = true;
    close.hidden = true;
    playing = false;
    // Visitor choice stays until the next scheduled window; no second player.
    lastSlot = Math.floor(Date.now() / windowMs);
    select(pool[(pool.indexOf(current) + 1) % pool.length]);
    watch.focus();
  });
  show();
  setInterval(show, 60000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) show(); });
})();
