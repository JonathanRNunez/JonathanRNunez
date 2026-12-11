const fs = require('fs');

function extractKeyframesBody(svg, name) {
  const startToken = `@keyframes ${name}{`;
  const startIdx = svg.indexOf(startToken);
  if (startIdx === -1) return null;
  let i = startIdx + startToken.length;
  let depth = 1;
  while (i < svg.length && depth > 0) {
    if (svg[i] === '{') depth++;
    else if (svg[i] === '}') depth--;
    i++;
  }
  return svg.slice(startIdx + startToken.length, i - 1);
}

/**
 * Post-processes Platane/snk SVG files so the snake visibly grows by +1 segment
 * every time it eats 2 colored contributions (up to maxExtraSegments).
 */
function growSnakeInSvg(filePath, maxExtraSegments = 8) {
  if (!fs.existsSync(filePath)) return;
  let svg = fs.readFileSync(filePath, 'utf8');

  if (svg.includes('/* grow-snake-applied */')) return;

  // 1. Collect all eaten contribution timestamps from @keyframes c...
  const eatTimes = [];
  const eatRegex = /@keyframes c[0-9a-zA-Z]+\{([\d.]+)%/g;
  let m;
  while ((m = eatRegex.exec(svg)) !== null) {
    eatTimes.push(parseFloat(m[1]));
  }
  eatTimes.sort((a, b) => a - b);

  // Every 2nd contribution eaten unlocks 1 new tail segment
  const unlockTimes = [];
  for (let i = 1; i < eatTimes.length && unlockTimes.length < maxExtraSegments; i += 2) {
    unlockTimes.push(eatTimes[i]);
  }
  if (unlockTimes.length === 0) return;

  const s2Body = extractKeyframesBody(svg, 's2');
  const s3Body = extractKeyframesBody(svg, 's3');
  if (!s2Body || !s3Body) return;

  const parseFrames = (body) => {
    const frames = [];
    const re = /([\d.,%\s]+)\{transform:translate\(([^)]+)\)\}/g;
    let fm;
    while ((fm = re.exec(body)) !== null) {
      const pcts = fm[1].trim().split(',').map(p => parseFloat(p)).filter(n => !Number.isNaN(n));
      for (const p of pcts) {
        frames.push({ pct: p, pos: fm[2] });
      }
    }
    frames.sort((a, b) => a.pct - b.pct);
    return frames;
  };

  const s2Frames = parseFrames(s2Body);
  const s3Frames = parseFrames(s3Body);
  if (s3Frames.length < 3 || s2Frames.length < 3) return;

  // Exact 1-cell step duration in percentage
  const stepPct = Math.max(0.25, Math.abs(s3Frames[1].pct - s2Frames[1].pct) || 0.35);

  let extraCss = '/* grow-snake-applied */';
  let extraRects = '';

  for (let k = 0; k < unlockTimes.length; k++) {
    const segIdx = 4 + k;
    const shift = (k + 1) * stepPct;
    const unlockPct = unlockTimes[k];

    // Shift all s3 keyframe stops by +shift, deduplicate & sort ascending
    const stopMap = new Map();
    for (const f of s3Frames) {
      // Ignore the 0% offscreen resting frame when shifting, keep 99.65% end frame
      if (f.pct === 0) continue;
      const np = Math.min(99.85, Math.max(0.05, +(f.pct + shift).toFixed(2)));
      stopMap.set(np, f.pos);
    }

    const sortedPcts = [...stopMap.keys()].sort((a, b) => a - b);
    const firstPos = stopMap.get(sortedPcts[0]) || '0px,-16px';

    let kfBody = `0%,${Math.max(0, +(unlockPct - 0.05).toFixed(2))}%{transform:translate(${firstPos});opacity:0}`;
    for (const p of sortedPcts) {
      const vis = p >= unlockPct && p < 99.4 ? 1 : 0;
      kfBody += `${p}%{transform:translate(${stopMap.get(p)});opacity:${vis}}`;
    }
    kfBody += `99.9%,100%{transform:translate(48px,-16px);opacity:0}`;

    extraCss += `@keyframes s${segIdx}{${kfBody}}.s.s${segIdx}{opacity:0;animation-name:s${segIdx}}`;

    // Full-bodied tail segments (11.2px tapering gently to 9.6px so snake looks solid & connected)
    const size = Math.max(9.6, +(11.2 - k * 0.1).toFixed(1));
    const offset = +((16 - size) / 2).toFixed(1);
    const rx = +(size * 0.32).toFixed(1);
    extraRects += `<rect class="s s${segIdx}" x="${offset}" y="${offset}" width="${size}" height="${size}" rx="${rx}" ry="${rx}"/>`;
  }

  svg = svg.replace('</style>', `${extraCss}</style>`);
  svg = svg.replace('</svg>', `${extraRects}</svg>`);
  fs.writeFileSync(filePath, svg, 'utf8');
  console.log(`[grow_snake] Updated ${filePath}: added ${unlockTimes.length} solid growing tail segments.`);
}

for (const p of process.argv.slice(2)) {
  growSnakeInSvg(p);
}
