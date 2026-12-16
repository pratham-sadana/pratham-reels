// node capture.js <reel.json> <timeline.json> <outdir> [stills]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');
const [reelP, tlP, out, mode] = process.argv.slice(2);
const FPS = 30;
(async () => {
  const reel = JSON.parse(fs.readFileSync(reelP, 'utf8')), tl = JSON.parse(fs.readFileSync(tlP, 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const errs = []; page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); page.on('pageerror', e => errs.push(String(e)));
  await page.goto('file://' + path.join(__dirname, 'engine.html'));
  await page.evaluate(async () => { await document.fonts.ready; });
  await page.evaluate(([r, t]) => window.setReel(r, t), [reel, tl]);

  const scenes = await page.evaluate(() => window.SCENES);
  const bad = tl.lines.filter(l => !scenes.includes(l.scene)).map(l => l.scene);
  if (bad.length) { console.error('Unknown scenes (fall back to bigtext):', bad.join(', ')); }
  const grab = async (fn, t, q = 0.93) => Buffer.from((await page.evaluate(([fn, t, q]) => {
    if (fn === 'cover') window.renderCover(); else window.render(t);
    return document.getElementById('c').toDataURL('image/jpeg', q).split(',')[1]; }, [fn, t, q])), 'base64');
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, 'cover.jpg'), await grab('cover', 0, 0.95));
  if (mode === 'stills') {
    for (const [i, l] of tl.lines.entries()) fs.writeFileSync(path.join(out, `still_${String(i).padStart(2, '0')}_${l.scene}.jpg`), await grab('frame', l.start + l.dur * 0.75));
  } else {
    const n = Math.ceil(tl.total * FPS);
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '18', path.join(out, 'video_noaudio.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = 0; f < n; f++) { const b = await grab('frame', f / FPS); if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  await browser.close();
  if (errs.length) { console.error('Render errors:\n' + errs.slice(0, 5).join('\n')); process.exit(2); }
  console.log('rendered', mode || 'video');
})();
